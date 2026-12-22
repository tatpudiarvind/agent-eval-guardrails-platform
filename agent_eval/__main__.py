import sys
from .cli import main as cli_main
from .api import serve
if len(sys.argv) > 1 and sys.argv[1] == "serve":
    serve(int(sys.argv[2]) if len(sys.argv) > 2 else 8000)
else:
    sys.exit(cli_main())
