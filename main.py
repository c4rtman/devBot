import config
from core.bot import DevBot

if __name__ == "__main__":
    config.require()
    DevBot().run(config.TOKEN, root_logger=True)
