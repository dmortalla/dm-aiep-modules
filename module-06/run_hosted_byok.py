"""Launch the hosted BYOK cockpit on a trusted single-user workstation."""

from pathlib import Path

from streamlit.web import cli

APP = Path(__file__).with_name("private_hosted_app.py")


def main() -> None:
    cli.main(
        [
            "run",
            str(APP),
            "--server.address=127.0.0.1",
            "--server.port=8502",
            "--browser.serverAddress=127.0.0.1",
            "--server.headless=true",
            "--server.enableCORS=true",
            "--server.enableXsrfProtection=true",
            "--server.maxMessageSize=1",
            "--browser.gatherUsageStats=false",
            "--client.showErrorDetails=none",
        ],
        prog_name="streamlit",
    )


if __name__ == "__main__":
    main()
