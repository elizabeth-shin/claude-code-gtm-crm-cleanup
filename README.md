# Clean up a messy CRM export with Claude Code

A step-by-step guide for go-to-market teams. Everything in this repo, including the script and the screenshots, comes from a real Claude Code session on the sample data.

| | |
| --- | --- |
| **Who it's for** | Sales ops, marketing ops, revenue ops, and SDR leads |
| **What you'll build** | A clean, deduplicated account list, an audit log, and a reusable cleanup script |
| **Time** | About 30 minutes |
| **Coding needed** | None. You describe the work in plain English. |

**Why I wrote this:** I work with GTM teams, and the same CRM export cleanup shows up every month. This guide teaches the pattern I use to hand that work to Claude Code safely.

## What's in this repo

```
README.md                    the tutorial (this page)
clean_accounts.py            the reusable script Claude Code wrote in Step 5
sample/accounts_export.csv   messy sample export (6 rows)
output/accounts_clean.csv    cleaned result (4 accounts)
output/changes_log.csv       every change and merge, for auditing
screenshots/                 Claude Code at each step
```

## Try the finished script

The script needs Python 3.7 or later and no extra packages.

```bash
python3 clean_accounts.py sample/accounts_export.csv --out-dir results
```

```
Read 6 rows from sample/accounts_export.csv
Wrote 4 accounts to results/accounts_clean.csv
Logged 17 entries to results/changes_log.csv: 14 standardized, 2 merged, 0 filled, 1 flagged
```

To run it on your own export, swap in your file name. The script never modifies your export, and it won't overwrite earlier results unless you add `--force`. It prints a warning for anything it isn't sure about, such as a non-US phone number, an unknown state, or a company name typed in all capitals.

The rest of this page shows how to build the same thing yourself with Claude Code.

---

You don't need to know how to code. You need to know what "clean" looks like for your data, and Claude Code handles the rest. By the end you will have:

- `accounts_clean.csv`: standardized, deduplicated, ready to import
- `changes_log.csv`: every change, so you can audit it
- `clean_accounts.py`: a reusable script for next month's export

## Why Claude Code for GTM work

Claude Code is an AI assistant that works directly with files on your computer. You describe what you want in plain English, and it reads your files, writes and runs the code, and shows you the result.

For GTM teams, that changes three things:

- **Repeatable work becomes a script.** The cleanup you do by hand every month becomes something you rerun in seconds.
- **You stay in control.** Claude Code asks before it changes files or runs commands, so you approve each step.
- **It works on real files, not pasted snippets.** It can handle an export with 20,000 rows, which a chat window cannot.

A good rule of thumb: if you do the same spreadsheet task more than twice, it is a Claude Code task.

## Set up in 10 minutes

1. **Install Claude Code.** Follow the one-command install for your computer in the [Claude Code docs](https://docs.claude.com/en/docs/claude-code/overview), then sign in with your Claude account.
2. **Make a project folder.** Create a folder called `crm-cleanup` and put your export in it. Name the file `accounts_export.csv`.
3. **Open Claude Code in that folder.** In your terminal, go to the folder and type `claude`. Claude Code can now see the files in that folder, and only those.
4. **Make a backup.** Copy your export to `accounts_export_ORIGINAL.csv` before you start. You will tell Claude Code not to touch the original, but a backup costs nothing.
5. **Stay in manual mode.** Check the bottom of the Claude Code window. If it says "auto mode on," press **Shift + Tab** until it says "manual mode." In manual mode, Claude Code asks before it creates files or runs commands.

If you want to practice first, use [`sample/accounts_export.csv`](sample/accounts_export.csv) from this repo. It has the problems most CRM exports have: extra spaces, mixed capitalization, inconsistent phone and state formats, and duplicates.

## Clean the export, step by step

Work in small steps and review each one. Each step below gives the prompt to type and what Claude Code does with it.

### Step 1: Ask what is wrong before fixing anything

> Look at accounts_export.csv and tell me what's messy about it. List the problems by column. Don't change any files yet.

Claude Code reads the file and reports problems column by column: trailing spaces in names, five different phone formats, states written as both "California" and "CA", and likely duplicates like *acme corp* and *Acme Corporation*. It even noticed that the 555 phone numbers look like sample data. Starting with a diagnosis means you agree on the problem before anything changes.

![Claude Code listing the problems in the export, column by column](screenshots/step1-diagnose.png)

*In this run, the file wasn't in the project folder yet. Claude Code said so, found the file elsewhere, and told me which copy it read. Put your export in the folder first to avoid this.*

### Step 2: Define what clean means

> Standardize the data this way: trim extra spaces, use title case for account names, strip websites down to the bare domain, lowercase emails, format US phones as (415) 555-0101, and use two-letter state codes. Show me 5 before-and-after rows first.

You set the rules, and Claude Code applies them. Asking for a preview lets you catch a wrong rule on 5 rows instead of 5,000.

![Claude Code showing five before-and-after rows without changing the file](screenshots/step2-preview.png)

Notice the notes at the end: it kept "LLC" in capitals instead of turning it into "Llc," and it pointed out that it wasn't merging anything, since the rules didn't cover that. Then it offered to edit the original file. Don't say yes. The next steps save the results to new files instead.

### Step 3: Find duplicates, but don't merge yet

> Looks right, but don't apply it yet. Find likely duplicate accounts. Treat rows as duplicates if they share an email domain or website. List each group and explain why you matched them.

In the sample, it finds two groups, the two Acme rows and the two Initech rows, and explains each match. You check the reasons and confirm, or tell it which matches are wrong.

![Claude Code listing the two duplicate groups and why each matched](screenshots/step3-duplicates.png)

### Step 4: Merge and save, without touching the original

> Merge each duplicate group into one row, keeping the values from the row with the most recent last_activity. Save the result as accounts_clean.csv. Save a changes_log.csv listing every change. Don't modify accounts_export.csv.

Before it writes anything, Claude Code shows you the code it wants to run and asks permission. This is your chance to check it. Here, the command reads the export, creates the two new files, and confirms afterward that the original is unchanged.

![Claude Code asking permission before running the merge](screenshots/step4-permission.png)

On the sample, the Acme group becomes one row:

| Field | Before (2 rows) | After |
| --- | --- | --- |
| account_name | acme corp / Acme Corporation | Acme Corporation |
| website | acme.com / www.acme.com | acme.com |
| contact_email | JANE.DOE@ACME.COM / jane.doe@acme.com | jane.doe@acme.com |
| phone | 415.555.0101 / (415) 555-0101 | (415) 555-0101 |
| state | California / CA | CA |
| owner | Sam / Priya | Priya (most recent activity) |

It also lists what to check before you import, instead of guessing: Initech's second contact (b.lumbergh@) was dropped in favor of the newer row, "Initech LLC" became "Initech," each merged account now has one owner, and Umbrella Co still has no email.

![Claude Code showing the four clean accounts and what to check before importing](screenshots/step4-merge.png)

The full result is in this repo: six messy rows become four clean accounts in [`output/accounts_clean.csv`](output/accounts_clean.csv), and [`output/changes_log.csv`](output/changes_log.csv) records 23 entries, covering every formatting change, both removed rows with their original contents, and every value the merge replaced.

### Step 5: Make it reusable

> Turn everything we just did into a Python script called clean_accounts.py that takes any export with these columns and produces the clean file and the change log. Add a short README explaining how to run it.

Claude Code wrote the script, then tested it on its own: on the sample, on made-up tricky rows (a UK phone number, a bad date, Gmail addresses, a missing column), and against the files from Step 4. The test caught a real problem. A company name typed in all capitals, like IBM, would become "Ibm." Claude Code added a warning for those cases and explained the extra rules it added, such as never matching two companies just because both use Gmail.

![Claude Code writing and testing clean_accounts.py](screenshots/step5-script.png)

Next month, you drop in the new export and run one command. The work you did once becomes a tool your team can share. The script in this repo is the one Claude Code wrote in this step.

## When something goes wrong

You fix problems the same way you started: by describing what you see. You don't need to read the code.

| What you see | What to type |
| --- | --- |
| An error message | "I got this error when I ran the script: [paste it]. What happened, and can you fix it?" |
| A wrong merge | "Northwind Traders and Northwind Logistics got merged, but they're different companies. Only match on exact domain, not similar names." |
| Missing rows | "The original had 4,812 rows and the clean file has 4,390. Show me which rows were dropped and why." |
| A format you don't want | "Keep international phone numbers as they are. Only reformat US numbers." |

The more specific you are, with real examples, exact counts, and what you expected, the faster it gets it right.

## Guardrails for customer data

CRM data is customer data, so treat it with the same care you would in your CRM.

- **Check your company's AI policy first.** Confirm you're allowed to process customer data with Claude Code, and on which plan.
- **Work on a copy.** Keep the original export untouched, and say so in your prompts.
- **Share only the columns you need.** If the task is about accounts, remove personal notes or deal amounts before you start.
- **Never paste passwords or API keys into a prompt.** If a script needs CRM access later, ask your admin how to store credentials safely.
- **Read before you approve.** Claude Code asks permission before it edits files or runs commands. Read the request, especially anything that deletes or overwrites.
- **Spot-check the output.** Before you import, open the clean file and check 10 rows against the original.

## Where to go next

Once the cleanup works, the same pattern of diagnosing, defining clean, previewing, and saving a script fits a lot of GTM work:

- Enriching an account list with industry and employee count from a file you already have
- Scoring leads against your ideal customer profile
- Turning a list of accounts into personalized one-pagers
- Summarizing competitor pricing pages each month

Save this as a starting prompt for any data cleanup:

> I have [file] with [columns]. First, tell me what's messy without changing anything. Then I'll tell you what clean looks like. Show me a preview of 5 rows before you apply changes, never modify the original file, and log every change you make.

---

## About the author

Written by **Elizabeth Shin, Ed.D.**, AI Enablement Architect. I design enablement programs that help teams put AI tools like Claude to work.

## License

[MIT](LICENSE). The sample data is fictional.
