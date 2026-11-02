"""让对话框在小屏幕上也能完整显示。

Windows 笔记本常见的 1366x768 / 1500x800 屏幕，放不下 1400x880 的对话框：
Qt 会按布局的最小尺寸撑住窗口，用户既缩不小，也看不到底部的按钮。
这里的做法是：初始尺寸限制在当前屏幕可用区域内；如果内容的最小尺寸仍然
超出屏幕，就把内容包进 QScrollArea（按钮区域随内容滚动），而不是裁掉。
"""
from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication, QFrame, QLayout, QScrollArea, QVBoxLayout, QWidget


def _screen_for(widget):
    parent = widget.parentWidget()
    if parent is not None:
        scr = parent.screen()
        if scr is not None:
            return scr
    scr = widget.screen()
    return scr or QApplication.primaryScreen()


def _wrap_scroll(dlg) -> bool:
    """把 dlg 顶层布局里的内容搬进一个可滚动容器；返回是否成功。"""
    lay = dlg.layout()
    if lay is None:
        return False
    if getattr(dlg, "_fit_scroll", None) is not None:
        return True
    margins = lay.contentsMargins()
    inner = QWidget()
    inner_lay = QVBoxLayout(inner)
    inner_lay.setContentsMargins(margins)
    inner_lay.setSpacing(lay.spacing())
    # 从 0 开始取，保持原来的上下顺序；反过来取会把界面倒过来。
    while lay.count():
        item = lay.takeAt(0)
        w = item.widget()
        if w is not None:
            inner_lay.addWidget(w)
        elif item.layout() is not None:
            holder = QWidget()
            holder.setLayout(item.layout())
            inner_lay.addWidget(holder)
        else:
            inner_lay.addItem(item)
    inner_lay.addStretch(1)
    lay.setContentsMargins(0, 0, 0, 0)
    lay.setSpacing(0)
    scroll = QScrollArea(dlg)
    scroll.setFrameShape(QFrame.NoFrame)
    scroll.setWidgetResizable(True)
    scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)
    scroll.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
    scroll.setWidget(inner)
    lay.addWidget(scroll)
    dlg._fit_scroll = scroll
    dlg._fit_inner = inner
    return True


def _fit(dlg, pref_w: int, pref_h: int, min_w: int, min_h: int,
         margin_x: int, margin_y: int, allow_scroll: bool) -> None:
    scr = _screen_for(dlg)
    if scr is None:
        dlg.resize(pref_w, pref_h)
        return
    avail = scr.availableGeometry()
    # 预留窗口边框/标题栏的空间，避免“刚好等于屏幕”时被裁掉一截
    max_w = max(320, avail.width() - margin_x)
    max_h = max(300, avail.height() - margin_y)
    lay = dlg.layout()
    if allow_scroll and lay is not None:
        ms = lay.minimumSize()
        if ms.width() > max_w or ms.height() > max_h:
            _wrap_scroll(dlg)
    # 目标尺寸先被屏幕限制，再考虑最小尺寸：屏幕本身比 min_w 还窄时
    # （离屏测试 800x800、部分小屏平板），不能反过来把窗口撑出屏幕。
    target_w = min(max(320, pref_w), max_w)
    target_h = min(max(300, pref_h), max_h)
    # 用 QWidget 的基类方法：CategoryManagerDialog 自己定义了 move(delta)，
    # 直接 dlg.move(x, y) 会调到那个业务方法上（TypeError）。
    QWidget.setMinimumSize(dlg, min(min_w, target_w), min(min_h, target_h))
    QWidget.resize(dlg, target_w, target_h)
    x = avail.x() + max(0, (avail.width() - target_w) // 2)
    y = avail.y() + max(0, (avail.height() - target_h) // 2)
    QWidget.move(dlg, x, y)


def fit_dialog(dlg, pref_w: int, pref_h: int, min_w: int = 560, min_h: int = 420) -> None:
    """把对话框限制在当前屏幕内；必要时给内容加滚动条。"""
    _fit(dlg, pref_w, pref_h, min_w, min_h, margin_x=48, margin_y=76, allow_scroll=True)


def fit_window(win, pref_w: int, pref_h: int, min_w: int = 860, min_h: int = 560) -> None:
    """主窗口版：只限制初始尺寸和最小尺寸，不包滚动区域。"""
    _fit(win, pref_w, pref_h, min_w, min_h, margin_x=24, margin_y=56, allow_scroll=False)
