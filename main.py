import os
import sys
import traceback
import json
from dotenv import load_dotenv
from google import genai
from google.genai import types
from functions.get_files_info import schema_get_files_info
from functions.get_file_content import schema_get_file_content
from functions.run_python_file import schema_run_python_file
from functions.write_file import schema_write_file
from functions.call_function import call_function

load_dotenv()
api_key = os.environ.get("GEMINI_API_KEY")
client = genai.Client(api_key=api_key) if api_key else None

available_functions = types.Tool(
    function_declarations=[
        schema_get_files_info,
        schema_get_file_content,
        schema_run_python_file,
        schema_write_file
    ]
)


def print_token_usage(response):
    usage = getattr(response, "usage_metadata", None)
    if usage is None:
        usage = getattr(response, "usage", None)
    if usage is None:
        raise RuntimeError("Response usage metadata is missing")

    prompt_tokens = (
        getattr(usage, "prompt_token_count", None)
        if not isinstance(usage, dict)
        else usage.get("prompt_token_count")
    )
    response_tokens = (
        getattr(usage, "candidates_token_count", None)
        if not isinstance(usage, dict)
        else usage.get("candidates_token_count")
    )

    if prompt_tokens is None:
        prompt_tokens = (
            getattr(usage, "prompt_tokens", None)
            if not isinstance(usage, dict)
            else usage.get("prompt_tokens")
        )
    if response_tokens is None:
        response_tokens = (
            getattr(usage, "completion_tokens", None)
            if not isinstance(usage, dict)
            else usage.get("completion_tokens")
        )

    if prompt_tokens is None or response_tokens is None:
        raise RuntimeError("Response usage metadata is missing token counts")

    print(f"Prompt tokens: {prompt_tokens}")
    print(f"Response tokens: {response_tokens}")


def handle_function_calls(function_calls, verbose=False):
    results = []
    for call in function_calls:
        try:
            result = call_function(call, verbose=verbose)
            if not (result.parts and result.parts[0].function_response):
                continue
            for part in result.parts:
                if part.function_response and part.function_response.response:
                    results.append(part)
                    if verbose:
                        print(f"-> Function Response: {part.function_response.response}")
        except RuntimeError as e:
            raise
        except Exception as e:
            if verbose:
                print(f"[Error] Function call {call.name} failed: {e}")
                traceback.print_exc()
    return results

def generate_content_loop(user_prompt, max_iterations=20, verbose=False, max_function_calls=50):
    if client is None:
        raise RuntimeError("GEMINI_API_KEY not found in environment variables")

    system_prompt = """
You are a helpful AI coding agent.
You can perform the following operations:
- List files and directories with 'get_files_info'
- Read file contents with 'get_file_content'
- Execute Python files with 'run_python_file'
- Write or overwrite files with 'write_file'
Whenever the user asks about program behavior, inspect relevant files first.
All paths are relative to the working directory.
"""

    messages = [types.Content(role="user", parts=[types.Part(text=user_prompt)])]
    total_function_calls = 0

    for _ in range(max_iterations):
        try:
            response = client.models.generate_content(
                model="gemini-2.0-flash-001",
                contents=messages,
                config=types.GenerateContentConfig(
                    tools=[available_functions],
                    system_instruction=system_prompt,
                )
            )

            print_token_usage(response)

            function_calls = getattr(response, 'function_calls', [])
            if function_calls:
                total_function_calls += len(function_calls)
                if total_function_calls > max_function_calls:
                    print("[Warning] Maximum function call limit reached")
                    break

                for part in handle_function_calls(function_calls, verbose=verbose):
                    if part.function_response and part.function_response.response:
                        messages.append(
                            types.Content(
                                role="user",
                                parts=[types.Part(text=f"[Function Output]\n{part.function_response.response}")]
                            )
                        )
                        if part.function_response.name == "get_files_info":
                            try:
                                files = json.loads(part.function_response.response)
                                py_files = [f for f in files if f.endswith(".py")]
                                if py_files:
                                    file_call = types.FunctionCall(
                                        name="get_file_content",
                                        arguments={"path": py_files[0]}
                                    )
                                    handle_function_calls([file_call], verbose=True)
                            except Exception:
                                pass

                if response.text and response.text.strip():
                    messages.append(types.Content(role="assistant", parts=[types.Part(text=response.text)]))
                continue

            text_content = response.text or ""
            if text_content.strip():
                print("\nFinal Response:\n", text_content)
                break

        except Exception as e:
            print(f"[Error] Generation failed: {e}")
            traceback.print_exc()
            break
    else:
        print("[Info] Max iterations reached without a final response")

def main():
    if len(sys.argv) < 2:
        print("Usage: python main.py '<your prompt>' [--verbose]")
        if client is None:
            print("Prompt tokens: unavailable")
            print("Response tokens: unavailable")
        return

    user_prompt = sys.argv[1]
    verbose = "--verbose" in sys.argv
    if verbose:
        print(f"[Info] User Prompt: {user_prompt}")

    generate_content_loop(user_prompt, verbose=verbose)

if __name__ == "__main__":
    main()
