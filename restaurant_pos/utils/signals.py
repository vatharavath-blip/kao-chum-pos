try:
    from PyQt5.QtCore import QObject, pyqtSignal

    class _GlobalSignals(QObject):
        # Emits a dictionary containing the mobile order data
        mobile_order_received = pyqtSignal(dict)
except ImportError:
    class _NoOpSignal:
        def connect(self, *_args, **_kwargs):
            pass

        def disconnect(self, *_args, **_kwargs):
            pass

        def emit(self, *_args, **_kwargs):
            pass

    class _GlobalSignals:
        def __init__(self):
            self.mobile_order_received = _NoOpSignal()

# Instantiate a single global signals object
signals = _GlobalSignals()
