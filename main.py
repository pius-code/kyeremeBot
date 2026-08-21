from core.Telegram import app


def main():
    print("Nudge is running")
    app.run_polling()


if __name__ == "__main__":
    main()
