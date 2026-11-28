# Contributing

Thanks for helping improve the Algorithm Update Checker.

## Reporting a problem

Open an [issue](../../issues/new/choose) and include:
- what you ran and what you expected
- the error message, if any
- your Python version (`python3 --version`)

**Never attach a real Search Console export.** It contains your or your client's data. Recreate the problem with the files in `examples/sample-export` or with made-up numbers.

## Making a change

1. Fork the repo and create a branch: `git checkout -b fix/short-description`.
2. Install the requirements: `python3 -m pip install -r requirements.txt`.
3. Make your change. Keep the scripts free of dependencies other than ReportLab.
4. Run the tests: `python3 -m unittest discover -s tests -v`.
5. Add a line to `CHANGELOG.md` under an "Unreleased" heading.
6. Open a pull request that explains what changed and why.

## Rules

- The `@nithinwebwrapper` watermark, credit lines and PDF lock must stay. Pull requests that remove or weaken them will be closed. See [LICENSE](LICENSE).
- Verdict thresholds must stay anchored on Google's published guidance. If you change one, explain why in the pull request.
- Keep the report wording plain and short.
