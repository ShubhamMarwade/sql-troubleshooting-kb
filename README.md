# SQL Troubleshooting Knowledge Base

A small Python project where I reproduce common SQL problems on a real database, work out why they happen,
write each one up as a knowledge base article, and search those articles in plain English. There is an optional
mode that asks an LLM (through Groq) to answer using only the articles it finds.

I started this because I kept hitting the same SQL mistakes (inflated totals after a join, `NOT IN` returning
nothing, "database is locked") and every time I fixed one I forgot the reason a week later. Writing each fix down
in a fixed format, and making the script prove the bug is real, turned out to be the most useful way to learn them.

## Table of contents
- [How it works](#how-it-works)
- [Project structure](#project-structure)
- [Setup](#setup)
- [Usage](#usage)
- [The problems covered](#the-problems-covered)
- [How the search works](#how-the-search-works)
- [AI mode with Groq](#ai-mode-with-groq)
- [Evaluation](#evaluation)
- [Limitations](#limitations)
- [Adding your own problem](#adding-your-own-problem)

## How it works

```
seed.py  ->  problems.py  ->  build_kb.py  ->  kb/*.md + kb/index.json  ->  search.py  ->  (optional) Groq
 sample DB    10 problems     runs each one     the articles                  TF-IDF         grounded answer
```

1. `seed.py` builds a small SQLite database (200 customers, 3000 orders, 400 addresses). It has a few deliberate
   quirks: some customers have no email, some never ordered, and three orders have no customer.
2. `problems.py` holds each problem: the symptom, the broken SQL, the fixed SQL, the cause and how to prevent it.
3. `build_kb.py` runs the broken and fixed SQL on a fresh copy of the database every time and stores the real output.
   If a problem does not produce a different result before and after the fix, the build stops. So nothing in the
   knowledge base is written from memory alone.
4. `search.py` takes a problem described in normal words and returns the closest articles.

## Project structure

```
sql-troubleshooting-kb/
├── seed.py          # creates the sample database
├── problems.py      # the 10 problems (edit this to add more)
├── build_kb.py      # reproduces problems, writes kb/
├── search.py        # search + optional Groq answer
├── evaluate.py      # retrieval accuracy check
├── kb/              # generated articles (KB-001.md ... KB-010.md, index.json)
├── .env.example     # template for your API key
└── .gitignore       # keeps .env out of git
```

## Setup

Needs Python 3.9 or newer. There are no packages to install, it only uses the standard library.

```bash
git clone https://github.com/ShubhamMarwade/sql-troubleshooting-kb
cd sql-troubleshooting-kb
python build_kb.py
```

For AI mode only:

```bash
cp .env.example .env      # on Windows: copy .env.example .env
```

Then open `.env` and paste your Groq key (free at console.groq.com):

```
GROQ_API_KEY=your_key_here
GROQ_MODEL=openai/gpt-oss-120b
```

`.env` is listed in `.gitignore`, so the key will not be pushed to GitHub.

## Usage

Build the knowledge base (safe to run again any time):

```bash
python build_kb.py
```

Search:

```bash
python search.py "total revenue doubled after joining addresses"
```

```
0.39  KB-001  Totals are inflated after joining a second one-to-many table
0.19  KB-004  INNER JOIN silently drops rows that have no match
0.11  KB-009  Error: ambiguous column name after a join
```

Search and get an AI answer:

```bash
python search.py "database is locked" --ai
```

Check accuracy:

```bash
python evaluate.py
```

## The problems covered

| ID | Problem | What goes wrong |
|----|---------|-----------------|
| KB-001 | Join fan-out | SUM doubles after joining a second one-to-many table (10728.08 instead of 5364.04) |
| KB-002 | `= NULL` | Comparison never true, 0 rows instead of 8 |
| KB-003 | `NOT IN` with NULLs | Returns 0 customers instead of 50 |
| KB-004 | INNER JOIN | Quietly drops 50 customers with no orders |
| KB-005 | Aggregate in WHERE | "misuse of aggregate" error, needs HAVING |
| KB-006 | UNIQUE violation | Duplicate email insert fails |
| KB-007 | Foreign key violation | Order references a customer that does not exist |
| KB-008 | Missing index | Query plan shows a full SCAN, becomes SEARCH after indexing |
| KB-009 | Ambiguous column | `id` exists in both tables |
| KB-010 | Database locked | Second writer blocked by an open transaction |

Each article in `kb/` follows the same layout: symptom, steps to reproduce, root cause, resolution, prevention.

## How the search works

I wanted it to run anywhere, so there is no vector database or ML library. It is plain TF-IDF with cosine similarity:

- text is lowercased, stop words are removed, and a simple suffix trim treats "joins" and "join" as the same word
- each article is built from its title (counted twice), symptom, keywords and cause
- rare words get more weight than common ones, so "foreign" matters more than "query"
- the query and every article are compared and the top 3 are returned

## AI mode with Groq

With `--ai`, the top 3 articles are sent to Groq along with your question. The prompt tells the model to answer
only from those articles, cite the article IDs, and say so if nothing fits instead of guessing. The point is that the
model explains the fixes I already verified rather than making up its own.

It uses Groq's OpenAI-compatible chat completions endpoint. If a model gets retired, change `GROQ_MODEL` in
`.env` to one from Groq's current model list. If the request fails, the script prints the error and the plain
search results still work.

## Evaluation

`evaluate.py` runs 20 test questions and checks whether the right article is first (top-1) and whether it is in
the top 3.

```
Top-1: 20/20 = 100% | Top-3: 20/20 = 100%
```

I wrote those 20 questions myself while looking at the articles, so this number is too optimistic. A better test
is asking other people to describe each problem in their own words. When I tried "orders report shows twice the
revenue", the right article was not first, because it shares almost no words with the article.

## Limitations

- Keyword matching cannot handle a description that uses completely different words from the article.
  Embeddings, or letting the LLM re-rank the top 5, would fix most of that.
- Only SQLite is covered. Some behaviour differs elsewhere (locking, error messages, query plans).
- Only 10 articles, and the sample data is small.
- AI mode needs internet and a Groq key, and I have not tested every Groq model.

## Adding your own problem

1. Add a dictionary to the list in `problems.py` with `title`, `symptom`, `cause`, `prevention`, `keywords`,
   `bad` and `fix` (and `fix_setup` if the fix needs a statement run first).
2. Run `python build_kb.py`. If the broken and fixed results are the same, it stops and tells you which one.
3. Add a test question to `evaluate.py` and re-run it.

Writing keywords the way a stranger would describe the problem, not the way you would, makes the biggest
difference to search quality.
