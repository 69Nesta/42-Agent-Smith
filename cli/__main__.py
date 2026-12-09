from dotenv import load_dotenv

from .cli import Cli

if __name__ == "__main__":
    load_dotenv()
    Cli().run()
