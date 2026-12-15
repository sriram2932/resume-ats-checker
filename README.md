# resume-ats-checker

I apply for a lot of remote roles, and I kept wondering the same thing
before sending each application: does my resume actually say the things
this advert asks for, in words a parser will find? So I built a small
checker. It compares a resume against a job advert, scores the match
out of 100, and lists the missing keywords in order of importance.

The honest part first: no real applicant tracking system publishes its
scoring, and they all differ. This is not a replica of any of them. It
is a transparent stand-in. Every point in the score is accounted for,
so when it says something is missing, you can see why and decide for
yourself. The gap list is the useful part, not the number.

## How the score works

- Keywords, 60 points. Terms are pulled from the advert two ways. A
  built-in list of known skills, matched with their aliases, so BOQ
  counts as bill of quantities and ML counts as machine learning. Then
  a frequency pass for terms the list does not know, at lower weight.
  A term weighs more when the advert repeats it or puts it under a
  requirements heading.
- Sections, 15 points. Summary, experience, skills and education
  headings a parser can find.
- Evidence, 15 points. Bullets with numbers in them, and bullets that
  start with a verb showing work was done.
- Basics, 10 points. Email, phone, a profile link, a sane length
  (300 to 1000 words), and no formatting that tends to break text
  extraction, like table rows or images.

It also warns about keyword stuffing. A term repeated 8 or more times
might please a parser, but a person reads it as padding.

One rule the suggestions always follow: only add a missing keyword if
it is true of you. The checker cannot know that. You do.

## Run it

Python 3.10 or newer, no dependencies, standard library only.

```bash
python3 -m resume_ats_checker check data/resume-strong.txt data/job-ai-evaluator.txt
python3 -m resume_ats_checker check data/resume-weak.txt data/job-ai-evaluator.txt
python3 -m resume_ats_checker keywords data/job-assistant-qs.txt
python3 -m resume_ats_checker rank data/job-ai-evaluator.txt data/resume-weak.txt data/resume-strong.txt
python3 scripts/demo.py
```

Reports come in text, Markdown or JSON:

```bash
python3 -m resume_ats_checker check resume.txt job.txt --format markdown --out report.md
python3 -m resume_ats_checker check resume.txt job.txt --min-score 65
```

Exit codes: 0 when the check ran and met `--min-score` if given, 1
when the score fell below it, 2 on bad input.

Inputs are plain text or Markdown. If your resume is a PDF or Word
file, copy the text out first. That is roughly what a parser sees
anyway, so checking the text is checking the right thing.

## Sample data and real results

The samples are made up: two adverts (a Tamil and English AI evaluator,
an assistant quantity surveyor) and two fictional resumes, one strong
and one weak. Running the demo gives:

- Strong resume against the evaluator advert: 97.4 / 100, coverage
  96%, 19 of 20 terms. The one gap is tutoring. This score is
  flattering, because I wrote the sample resume to fit that advert.
  A real resume against a real advert will not score like this.
- Weak resume against the same advert: 2.5 / 100, coverage 0%. It is
  polite, generic, and says none of the things the advert asks for.
  No sections, no bullets, no contact details. This is the resume that
  gets filtered out before a person ever sees it.
- Strong resume against the quantity surveyor advert: 72.2 / 100,
  coverage 54%, 12 of 23 terms. The gaps are real ones a person would
  weigh: subcontractor, CostX, Cubicost, final account, forecasting,
  progress claim. Same resume, different advert, different answer.
  That is the whole point of checking per application.

Example reports are in `examples/`.

## Tests

58 tests, standard library unittest, also pytest compatible:

```bash
python3 -m unittest discover -s tests
```

Two bugs the first run caught, both fixed and covered: the word
"accounts" inside "final accounts" made an advert look like it wanted
accounting, and a single pipe character in a contact line was flagged
as a table. Aliases that are too broad do more harm than good, so a few
were removed rather than kept.

## Limits

- The skill list leans towards my fields: quantity surveying,
  construction, data, machine learning, AI training and writing. The
  frequency pass catches other terms, but at lower weight.
- Matching is word based, with light stemming and aliases. It does not
  understand meaning. "Led a team" will not match "leadership" unless
  the alias list says so.
- It reads text only. It cannot judge layout, and it cannot tell
  whether a claim on the resume is true.
- A high score does not get you the job. It only means the resume says
  what the advert asked for. A person still makes the final call.

## Layout

- `resume_ats_checker/skills.py`: the known skills, aliases, stopwords
- `resume_ats_checker/text.py`: normalising, stemming, phrase counting
- `resume_ats_checker/analyze.py`: keyword extraction and the score
- `resume_ats_checker/report.py`: text, Markdown and JSON reports
- `resume_ats_checker/cli.py`: the `check`, `keywords` and `rank` commands
- `data/`: sample adverts and fictional resumes
- `examples/`: generated reports from the samples
- `tests/`: the test suite

## Licence

MIT. See LICENSE.
