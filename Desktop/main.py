import config
from gui import App

if __name__ == "__main__":
    for p in [config.INPUT_FOLDER, config.OUTPUT_FOLDER, config.OLD_FOLDER]:
        p.mkdir(parents=True, exist_ok=True)
    app = App()
    app.mainloop()
