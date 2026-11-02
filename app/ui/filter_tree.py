"""左侧标签筛选树：手动模式下支持在同一个分类里拖动排序。"""
from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QAbstractItemView, QTreeWidget


class FilterTagTree(QTreeWidget):
    orderChanged = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setHeaderHidden(True)
        self.setColumnCount(1)
        self.setDragDropMode(QAbstractItemView.NoDragDrop)
        self.setDragEnabled(False)
        self.setAcceptDrops(False)
        self.setDropIndicatorShown(False)

    def set_manual(self, on: bool) -> None:
        self.setDragEnabled(bool(on))
        self.setAcceptDrops(bool(on))
        self.setDropIndicatorShown(bool(on))
        self.setDragDropMode(QAbstractItemView.InternalMove if on else QAbstractItemView.NoDragDrop)
        self.setDefaultDropAction(Qt.MoveAction if on else Qt.IgnoreAction)

    def dropEvent(self, event) -> None:
        src = self.currentItem()
        target = self.itemAt(event.position().toPoint())
        # 只允许同一分类下的标签相互换位；分类标题本身不参与拖动。
        if (src is None or target is None or src.parent() is None or
                target.parent() is None or src.parent() is not target.parent() or
                self.dropIndicatorPosition() == QAbstractItemView.OnItem):
            event.ignore()
            return
        super().dropEvent(event)
        self.orderChanged.emit()
