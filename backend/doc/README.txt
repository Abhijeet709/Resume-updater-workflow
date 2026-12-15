RESUME UPDATER — BACKEND DOCUMENTATION
======================================

Who this is for
---------------
These notes are for someone new to the project, including an intern on their
first week. You do not need to know the whole codebase before you start.
Read this file first. Then open the other text files in the order below.

Where the code lives
--------------------
All of the Python program is in this folder:

    backend/src/resume_updater/

The website the user sees is a separate folder at the top of the repository:

    frontend/

The website does not rewrite resumes. It only sends the job text and the
uploaded file to the Python program, then shows the answer.

How to read these files
-----------------------
Open them in a normal text editor. They are plain .txt files, not web pages,
so diagrams are drawn with characters.

  1. architecture.txt
     The big picture. What problem the program solves, which folders exist,
     and why the code is split the way it is.

  2. sequence.txt
     A story of one run, step by step. What happens when someone uses the
     command line, and what happens when someone uses the website.

  3. class-diagram.txt
     The "forms" the program fills in. In code these are called models or
     classes. This file draws them and explains every box.

  4. pipeline.txt
     The eight steps in detail: what each step reads, what it writes, and
     which file on disk appears after it.

  5. schemas.txt
     A field-by-field dictionary. If you see a name like "must_haves" in the
     code and do not know what it stores, look here.

  6. scoring.txt
     How the program turns a resume-versus-job comparison into a percentage.
     The percentage is a worksheet, not a guess from the AI.

  7. adapters.txt
     The only places that talk to the outside world: the AI, web search, and
     reading or writing resume files.

  8. interfaces.txt
     How a human starts a run: the command-line flags, and the web addresses
     the website calls.

  9. configuration.txt
     The settings in the .env file, and what happens if a key is missing.

  10. extending.txt
      How to add a new step later without rewriting everything, and what the
      tests are checking.

  11. repository-map.txt
      A list of every source file and one sentence about it. Use this when
      you are lost in the folder tree.


The one idea, said slowly
-------------------------
Imagine a paper folder for one job application. The folder starts almost
empty. You write the job description on one sheet. You write research notes
on another. You write a structured copy of the person's real resume. You
write a list of what matches and what is missing. You write a rewritten
resume that only rephrases things the person already did. You check that
rewrite for lies. You fill in a score sheet. You photocopy the finished
pages into an output folder.

That paper folder is one Python object named PipelineContext.

Eight functions take turns with that same object. They do not call each
other. Function 2 does not know function 3 exists. Each function only looks
at the sheets that earlier functions have already filled in, then fills in
its own sheet.

The list of functions, in order, is:

    1. normalize_job       turn the job posting into a tidy form
    2. research_company    look up the company, or admit we did not
    3. parse_resume        turn the resume file into a tidy form
    4. analyze_gaps        compare the resume to the job
    5. rewrite_resume      rephrase the resume for this job
    6. verify              reject the rewrite if it invented a skill
    7. score_fit           calculate a percentage with a fixed formula
    8. write_outputs       save the finished files

A "run" means one pass through those eight steps for one job and one resume.


Words you will see everywhere
-----------------------------
Stage
    One of the eight steps. In the code, a stage is a file with a function
    named run. Example: stages/parse_resume.py contains run(ctx).

Context, or ctx
    The paper folder. Short for PipelineContext. Every stage receives the
    same ctx and is allowed to set fields on it.

Schema, or model
    A form with named blanks. If a blank is supposed to be text, the program
    refuses a number. These forms are written with a library called Pydantic.
    You will see the word BaseModel in the schema files. That means "this
    class is a form."

LLM
    Large language model. The AI that reads text and writes text. This
    project can use OpenAI's hosted model, or a model running on your own
    computer through a program called Ollama.

Prompt
    The instructions we send to the AI before we send it the job or the
    resume. They live in the prompts folder as markdown files. The word
    "prompt" here means "the instruction sheet," not a question the user
    typed.

Adapter
    A small wrapper around someone else's service. The rest of the program
    says "please turn this into JSON." The adapter knows whether to call
    OpenAI or Ollama. If we change vendors later, we change the adapter, not
    all eight stages.

CLI
    Command-line interface. You type a command in a terminal instead of
    clicking a button. The command in this project is resume-updater.

API
    A program that waits for requests over the network. Our API is built
    with FastAPI. The website sends it a form and gets JSON back. JSON is
    text shaped like labeled boxes, which both Python and the browser can
    read.

Artifact
    A file saved so a human can inspect what a stage decided. Example:
    job.json is the tidy job form after step 1.

Ground truth
    The original resume. We may rephrase it. We may not add a tool, a job
    title, or a number that was not already there.


Two rules that matter more than the folder layout
--------------------------------------------------
1. The skill list is closed.
   The skills written on the original resume, plus a small dictionary of
   nicknames (for example "JS" meaning "JavaScript"), are the only skills
   the rewritten resume is allowed to mention. The check is in code, in the
   verify stage. A polite instruction to the AI is not enough, because the
   AI sometimes ignores instructions.

2. The percentage is arithmetic.
   The score stage does not ask the AI "what are this person's chances?"
   It adds up weighted coverage numbers from a worksheet in scoring/weights.py.
   That way a smoother sentence cannot quietly raise the score.


A tiny example you can hold in your head
-----------------------------------------
Jordan's resume says: Python, SQL, PostgreSQL, AWS, CI/CD.
The job says: must have Python, SQL, PostgreSQL, AWS, and CI/CD.
The job also says: Kafka would be nice.

The program may rewrite Jordan's bullets so the words Python and AWS show
up near the top, because Jordan really did those things.

The program may not add a bullet that says Jordan used Kafka.
The gap list will say Kafka is missing.
The score will be lower because of that gap.
The "what to learn next" list will mention Kafka.
That learning list is advice. It is not copied onto the resume.
