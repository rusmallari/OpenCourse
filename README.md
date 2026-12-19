# OpenCourse

# OpenCourse

A CSUF Course Scheduling Assistant

## Team Members

- Tong Chhin
- Ernesto Gomez
- Russel Mallari

CPSC 481-02 - Artificial Intelligence
California State University, Fullerton

## Project Overview

OpenCourse is an AI-based course scheduling assistant that helps students generate conflict-free class schedules based on their personal preferences. The application uses a large language model to interpret natural-language requests and a Constraint Satisfaction Problem (CSP) algorithm to generate and rank valid schedules.

The dataset contains 179 sections from 43 CSUF computer science courses offered in Spring 2027.

## Technologies Used

- Python
- OpenAI API (gpt-4o-mini)
- Pydantic
- Python-dotenv
- CSV and JSON

## Installation

Clone the repository:

```bash
git clone https://github.com/rusmallari/OpenCourse.git
cd OpenCourse
```

Create and activate a virtual environment:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

## API Configuration

To enable LLM-based preference parsing, create a `.env` file in the project directory and add:

```text
OPENAI_API_KEY=your_api_key_here
```

An API key is optional. The application includes a regular-expression backup parser that allows it to operate without an API key.

## Running the Application

### Interactive Mode

```bash
python3 app.py
```

### Command-Line Mode

```bash
python3 scheduler.py "CPSC 490 and CPSC 464, no Fridays, nothing before 10am" --table
```

### Offline Mode

```bash
python3 scheduler.py "CPSC 490 and CPSC 464, no Fridays" --table --offline
```

### Command-Line Options

- `--table`: Displays schedules in table format.
- `--offline`: Uses the backup preference parser.
- `--limit`: Specifies the number of schedules to display.
- `--help`: Displays available command-line options.

## Project Structure

| File | Description |
|---|---|
| app.py | Interactive terminal interface for student requests. |
| scheduler.py | CSP scheduling algorithm using backtracking, MRV, and forward checking. |
| ranking.py | Heuristic scoring and schedule ranking. |
| visualization.py | Formats and displays generated schedules. |
| llm.py | Natural-language preference parsing and OpenAI integration. |
| loader.py | Loads course data and checks scheduling conflicts. |
| preferences.py | Validates student preferences and hard constraints. |
| requirements.txt | Required Python dependencies. |
| dataset/ | Spring 2027 CSV and JSON course datasets. |
| .gitignore | Excludes private and unnecessary files from Git. |
| .env.example | API configuration template. |
| README.md | Project documentation and usage instructions. |

## Scheduling Algorithm

OpenCourse uses the following artificial intelligence techniques:

- Constraint Satisfaction Problems (CSP)
- Backtracking search
- Minimum Remaining Values (MRV)
- Forward checking
- Heuristic scoring

Hard constraints eliminate invalid schedules, while soft preferences determine how valid schedules are ranked.

## Example Results

For a request containing CPSC 490 and CPSC 464, no Friday classes, and no classes before 10 AM, the application generated seven feasible schedules and displayed the top three.

## Limitations

- Currently limited to CSUF computer science courses for Spring 2027.
- Uses a terminal-based interface.
- Offline parsing supports common scheduling requests but is less flexible than LLM-based parsing.
- Course enrollment information is based on a dataset snapshot.

## Future Improvements

- Web-based graphical user interface.
- Support for additional majors and semesters.
- Expanded performance testing.
- Improved schedule visualization.
