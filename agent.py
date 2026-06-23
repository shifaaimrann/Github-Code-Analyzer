import os
import sys
from google import genai
from google.genai import types
from google.genai.errors import APIError

def get_gemini_client() -> genai.Client:
    """Initializes and returns the Gemini API client if the API key is present."""
    if not os.environ.get("GEMINI_API_KEY"):
        print("Error: GEMINI_API_KEY environment variable is not set.", file=sys.stderr)
        print("Please set it using: export GEMINI_API_KEY='your_key'", file=sys.stderr)
        sys.exit(1)
    return genai.Client()

def read_local_file(file_path: str) -> str:
    """Reads the content of a local file (.py or .js)."""
    if not file_path.endswith(('.py', '.js')):
        raise ValueError("Unsupported file type. Only .py and .js files are allowed.")
    
    try:
        with open(file_path, 'r', encoding='utf-8') as file:
            return file.read()
    except FileNotFoundError:
        raise FileNotFoundError(f"The file at {file_path} could not be found.")
    except Exception as e:
        raise IOError(f"Error reading file {file_path}: {str(e)}")

def review_code(file_content: str) -> str:
    """
    Executes a two-stage autonomous code review pipeline.
    Stage 1: Analyst persona identifies bugs, security flaws, and optimizations.
    Stage 2: Verifier persona filters false positives and formats a Markdown report.
    """
    client = get_gemini_client()
    
    # Define the models to use (using current standard models)
    analyst_model = "gemini-2.5-flash"
    verifier_model = "gemini-2.5-pro"

    # --- Stage 1: Code Analyst ---
    analyst_system_instruction = (
        "You are an expert Code Analyst. Analyze the provided source code for "
        "syntax errors, security vulnerabilities, and performance bottlenecks. "
        "Provide a detailed, raw assessment of all potential issues."
    )
    
    try:
        analyst_response = client.models.generate_content(
            model=analyst_model,
            contents=f"Analyze this source code:\n\n{file_content}",
            config=types.GenerateContentConfig(
                system_instruction=analyst_system_instruction,
                temperature=0.2,
            )
        )
        raw_analysis = analyst_response.text
    except APIError as e:
        return f"API Error during analysis stage: {str(e)}"
    except Exception as e:
        return f"Unexpected error during analysis stage: {str(e)}"

    # --- Stage 2: Verifier & Formatter ---
    verifier_system_instruction = (
        "You are an expert Code Review Verifier. Review the raw code analysis report "
        "against the original source code. Filter out false positives, hallucinations, "
        "or nitpicks. Format the remaining valid critical issues into a strict, clean Markdown report. "
        "Structure the report with clear headings: ## Critical Issues, ## Security Flaws, and ## Optimizations."
    )
    
    verifier_prompt = (
        f"Original Source Code:\n```\n{file_content}\n```\n\n"
        f"Raw Analysis Report:\n{raw_analysis}\n\n"
        f"Verify the analysis and generate the final filtered Markdown report."
    )

    try:
        verifier_response = client.models.generate_content(
            model=verifier_model,
            contents=verifier_prompt,
            config=types.GenerateContentConfig(
                system_instruction=verifier_system_instruction,
                temperature=0.1,
            )
        )
        return verifier_response.text
    except APIError as e:
        return f"API Error during verification stage: {str(e)}"
    except Exception as e:
        return f"Unexpected error during verification stage: {str(e)}"

if __name__ == "__main__":
    # Example execution usage
    import argparse

    parser = argparse.ArgumentParser(description="Autonomous Code Review Agent")
    parser.add_argument("file_path", help="Path to the .py or .js file to review")
    args = parser.parse_args()

    try:
        print(f"Reading {args.file_path}...")
        content = read_local_file(args.file_path)
        
        print("Running dual-stage AI code review pipeline...")
        markdown_report = review_code(content)
        
        print("\n=== Final Code Review Report ===\n")
        print(markdown_report)
        
    except Exception as error:
        print(f"Execution Error: {str(error)}", file=sys.stderr)
        sys.exit(1)