# Gridfinity Workshop — privacy policy

Effective: 23 December 2026

Gridfinity Workshop is an independent, open-source skills-only plugin maintained through [Dr1zak/gridfinity-workshop-codex](https://github.com/Dr1zak/gridfinity-workshop-codex). It has no developer-operated server, account system, analytics, advertisements, or telemetry.

## Data used to perform a task

The workflow processes only task inputs that you provide or designate: drawer and printer dimensions, tool descriptions and measurements, calibrated photographs, project settings, generated CAD geometry, and optional fit-check documents. A photograph may incidentally contain identifying information. Crop out unrelated people, labels, documents, locations and other private content before sharing it. The skill does not need identity documents, payment information, medical data, passwords or API keys.

The purposes are to calibrate measurements; design, inspect and validate geometry; display previews; and export the files you request. The included scripts perform these operations in the execution environment chosen by ChatGPT or Codex, or directly on your computer. They do not transmit your photos, CAD files, prompts or settings to the repository maintainer or a developer-operated service.

## Recipients and network access

- ChatGPT or Codex receives the information you submit and handles it under OpenAI's own policies and your product or workspace controls. See [OpenAI's Privacy Policy](https://openai.com/policies/privacy-policy/). Local execution does not by itself mean that information shared with the AI host stays solely on your computer.
- The optional dependency installer contacts PyPI (and its package file hosts), the official OpenSCAD snapshot download site, and GitHub to retrieve software. These providers may receive the normal IP address and request metadata associated with downloads. The installer does not attach design inputs or photographs to those requests. Dependency installation requires your explicit authorization in the skills workflow; use the read-only, offline runtime check if you do not want to download anything.
- If you voluntarily open a GitHub support issue, GitHub and other issue participants can see the details you upload. Public issues are public; do not include private photos or credentials. GitHub's own privacy and retention policies apply.

## Retention and control

The plugin maintainer does not collect or retain task inputs or generated outputs because the plugin has no developer-operated service or telemetry. Files stay in the task output location you choose until you remove them or the host's retention policies apply. Generated results, source photos, and project settings can be removed through your local filesystem or the host's file-management controls. Confirmed settings are saved only when you request persistence. OpenAI manages chat and hosted file retention under its own product policies; use the relevant ChatGPT or Codex account controls to manage that data. Optional runtime packages remain installed locally until you remove them.

If you choose to provide information through a public support issue, it is subject to GitHub's retention and availability controls. You can remove your own posted details or request assistance from the maintainers or GitHub; copies already made by others may remain.

## Contact

For privacy or support questions, follow [SUPPORT.md](SUPPORT.md). Do not post sensitive personal information in a public issue. Report security vulnerabilities through GitHub's private vulnerability reporting when available.
