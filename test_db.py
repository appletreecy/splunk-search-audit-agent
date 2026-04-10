from dotenv import load_dotenv

from app.database import test_connection, init_db


def main():
    load_dotenv("app/.env")
    test_connection()
    init_db()


if __name__ == "__main__":
    main()