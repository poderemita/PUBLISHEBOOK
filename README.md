![PUBLISHEBOOK](assets/logo.png)

# PUBLISHEBOOK

A Codex skill for turning a manuscript into an editable DOCX, a reflowable EPUB, a reading PDF, or a print edition. It also helps you research a topic, edit chapters, design covers, and check files for Lulu and Clube de Autores.

A small revision can change page count, spine width, and cover alignment. PUBLISHEBOOK checks the files against the current project and flags what needs another review before you submit.

## Who can use it?

| Audience | Example projects |
| --- | --- |
| Independent authors and publishers | Novels, nonfiction books, and illustrated editions |
| Clothing brands and fashion designers | Seasonal lookbooks, collection catalogs, and garment care guides |
| Uniform suppliers, schools, and employers | Uniform catalogs, sizing handbooks, and dress code guides |
| Educators and training teams | Workbooks, course materials, and onboarding manuals |
| Editors and book designers | Manuscript reviews, cover layouts, and production audits |

## Try it in Codex

Clone the repository into your personal skills directory.

~~~bash
git clone https://github.com/poderemita/PUBLISHEBOOK.git ~/.codex/skills/publishebook
~~~

Open a new Codex session and try this request.

~~~text
Use $publishebook to turn our approved uniform specifications into a
digital sizing handbook and a printed catalog. Preserve every measurement,
flag missing sizes, and suggest a cover concept for each format.
~~~

US English is the default for new books and reports. You can request a different language for either one. Existing manuscripts keep their original language unless you request a translation.

## Build and verify files

For local builds, use Python 3.11 or later in a virtual environment. Run these commands from the repository root.

~~~bash
python -m pip install -r requirements.txt
python scripts/publishebook.py plan templates/project.json
~~~

PDF rendering uses Chrome. Full EPUB validation requires EPUBCheck and DAISY Ace. See the [production guide](references/production.md) for setup, sample builds, and delivery instructions.

PUBLISHEBOOK prepares local files and records outstanding checks. It does not upload your book or guarantee publisher acceptance. Review [publisher requirements](references/products.md) and the [quality checklist](references/quality.md) before submission.
