import os

def get_files_info(working_directory, directory="."):
    full_path = os.path.abspath(os.path.join(working_directory, directory))
    working_directory_abs = os.path.abspath(working_directory)

    if not full_path.startswith(working_directory_abs):
        return f'   Error: Cannot list "{directory}" as it is outside the permitted working directory'

    if not os.path.isdir(full_path):
        return f'   Error: "{directory}" is not a directory'

    entries = os.listdir(full_path)
    parts = []

    for entry in entries:
        entry_path = os.path.join(full_path, entry)
        is_dir = os.path.isdir(entry_path)
        file_size = os.path.getsize(entry_path) if not is_dir else 0

        parts.append(
            f"- {entry}: file_size={file_size} bytes, is_dir={is_dir}"
        )

    return "\n".join(parts)


from google.genai import types

schema_get_files_info = types.FunctionDeclaration(
    name="get_files_info",
    description="Lists files in the specified directory along with their sizes, constrained to the working directory.",
    parameters=types.Schema(
        type=types.Type.OBJECT,
        properties={
            "directory": types.Schema(
                type=types.Type.STRING,
                description="The directory to list files from, relative to the working directory. If not provided, lists files in the working directory itself.",
            ),
        },
    ),
)
