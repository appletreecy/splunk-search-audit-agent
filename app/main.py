from pprint import pprint

from app.agent_service import run_agent_pipeline


def main():
    result = run_agent_pipeline()
    pprint(result)


if __name__ == "__main__":
    main()