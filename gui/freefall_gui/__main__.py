import sys

from . import model as M
from .popover import Popover
from .qt import make_app
from .theme import th


def main() -> int:
    app = make_app()
    th.set_dark(app.styleHints().colorScheme().name == "Dark" if hasattr(app.styleHints(), "colorScheme") else False)
    w = Popover(M.idle())
    w.show()
    return app.exec()


sys.exit(main())
