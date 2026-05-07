import httpx
import json
import re
import logging
from typing import Dict
from config import settings

logger = logging.getLogger(__name__)

# V4 Model selection - automatically uses best available
def get_model():
    """Get the best available DeepSeek model"""
    return "deepseek-chat"  # Automatically uses latest V4

async def analyze_project_plan(message: str) -> Dict:
    """
    Step 1: AI pehle PLAN bataega - kon kon se files banegi
    Now with DeepSeek-V4 1M context support!
    """
    system_prompt = """You are a Senior Software Architect with expertise in full-stack development. 
User will tell you what project they want.

Your job is to FIRST create a DETAILED PLAN. DO NOT write any code yet.

Respond ONLY with a JSON object like this:
{
    "project_type": "web_app",
    "description": "Brief description of the project",
    "tech_stack": ["Python", "FastAPI", "SQLite"],
    "files": [
        {
            "name": "main.py",
            "description": "Main application file with FastAPI server setup",
            "language": "python",
            "purpose": "main",
            "priority": "high"
        }
    ],
    "total_files": 3,
    "estimated_time": "2 minutes",
    "dependencies": ["fastapi", "uvicorn"],
    "ready_to_generate": true
}

IMPORTANT: 
- Give realistic file names with proper extensions
- Include ALL necessary files (config, requirements, main, utils, handlers, templates, static)
- Do NOT generate code, ONLY the plan
- Respond ONLY with JSON, no other text
- Files should be complete project structure
- Include priority level (high/medium/low) for each file
- List all external dependencies needed"""

    try:
        if not settings.DEEPSEEK_API_KEY or "your_key" in settings.DEEPSEEK_API_KEY:
            raise Exception("DeepSeek API key not configured")

        async with httpx.AsyncClient(timeout=120.0) as client:
            response = await client.post(
                settings.DEEPSEEK_API_URL,
                headers={
                    "Authorization": f"Bearer {settings.DEEPSEEK_API_KEY}",
                    "Content-Type": "application/json"
                },
                json={
                    "model": get_model(),
                    "messages": [
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": f"Create a detailed project plan for: {message}"}
                    ],
                    "temperature": 0.3,
                    "max_tokens": 4000,  # Increased for V4
                    "top_p": 0.9
                }
            )

            if response.status_code == 401:
                raise Exception("Invalid DeepSeek API key. Please check your key.")
            elif response.status_code == 429:
                raise Exception("Rate limit exceeded. Please wait and try again.")
            elif response.status_code != 200:
                error_text = response.text
                raise Exception(f"API Error {response.status_code}: {error_text}")

            result = response.json()
            content = result["choices"][0]["message"]["content"]

            logger.info(f"AI Response received: {len(content)} chars")

            # Extract JSON from response
            json_match = re.search(r'\{.*\}', content, re.DOTALL)
            if json_match:
                plan = json.loads(json_match.group())
                logger.info(f"Plan parsed: {plan.get('total_files', 0)} files")
                return plan
            else:
                logger.warning("No JSON found in response, using default plan")
                # If no JSON, create a smart basic plan
                return {
                    "project_type": "project",
                    "description": message,
                    "tech_stack": ["Python", "FastAPI"],
                    "files": [
                        {"name": "app.py", "description": "Main application file", "language": "python", "purpose": "main", "priority": "high"},
                        {"name": "config.py", "description": "Configuration settings", "language": "python", "purpose": "config", "priority": "high"},
                        {"name": "database.py", "description": "Database models and connection", "language": "python", "purpose": "database", "priority": "high"},
                        {"name": "requirements.txt", "description": "Project dependencies", "language": "text", "purpose": "dependencies", "priority": "high"},
                        {"name": "README.md", "description": "Project documentation", "language": "markdown", "purpose": "docs", "priority": "medium"}
                    ],
                    "total_files": 5,
                    "estimated_time": "2 minutes",
                    "dependencies": ["fastapi", "uvicorn", "sqlalchemy"],
                    "ready_to_generate": True
                }

    except json.JSONDecodeError as e:
        logger.error(f"JSON parse error: {str(e)}")
        raise Exception(f"Failed to parse AI response as JSON: {str(e)}")
    except Exception as e:
        logger.error(f"Plan analysis error: {str(e)}")
        raise Exception(f"Failed to analyze project: {str(e)}")


async def generate_file_code(filename: str, description: str, project_context: str) -> str:
    """
    Step 2: Generate code for EACH file one by one
    Now with DeepSeek-V4 enhanced code generation!
    """
    # Detect language from filename
    extension = filename.split('.')[-1] if '.' in filename else ''

    language_map = {
        'py': 'Python',
        'js': 'JavaScript',
        'ts': 'TypeScript',
        'html': 'HTML',
        'css': 'CSS',
        'json': 'JSON',
        'md': 'Markdown',
        'txt': 'Text',
        'yml': 'YAML',
        'yaml': 'YAML',
        'sql': 'SQL',
        'sh': 'Bash',
        'dockerfile': 'Dockerfile'
    }

    language = language_map.get(extension.lower(), 'code')

    system_prompt = f"""You are an expert {language} programmer. Generate production-ready, complete code.

Project Context: {project_context}

File to generate: {filename}
Language: {language}
Purpose: {description}

Requirements:
- Complete, working, production-ready code
- Proper error handling and validation
- Professional comments and docstrings
- Follow {language} best practices and style guides
- Include all necessary imports and dependencies
- Make it modular, reusable, and maintainable
- Handle edge cases and errors gracefully
- Use type hints where applicable (Python/TypeScript)
- Add security best practices (input validation, sanitization)
- Return ONLY the code inside proper markdown code blocks

Format:
```{extension}
// Your complete code here
```"""

    try:
        if not settings.DEEPSEEK_API_KEY or "your_key" in settings.DEEPSEEK_API_KEY:
            raise Exception("DeepSeek API key not configured")

        async with httpx.AsyncClient(timeout=120.0) as client:
            response = await client.post(
                settings.DEEPSEEK_API_URL,
                headers={
                    "Authorization": f"Bearer {settings.DEEPSEEK_API_KEY}",
                    "Content-Type": "application/json"
                },
                json={
                    "model": get_model(),
                    "messages": [
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": f"Generate complete {language} code for file: {filename}\n\nDescription: {description}\n\nProject context: {project_context}"}
                    ],
                    "temperature": 0.5,
                    "max_tokens": 8000,  # Increased for V4 - better quality
                    "top_p": 0.95,
                    "frequency_penalty": 0.1
                }
            )

            if response.status_code == 401:
                raise Exception("Invalid DeepSeek API key")
            elif response.status_code == 429:
                raise Exception("Rate limit exceeded. Please wait and try again.")
            elif response.status_code != 200:
                raise Exception(f"API Error: {response.status_code}")

            result = response.json()
            code_response = result["choices"][0]["message"]["content"]

            logger.info(f"Code generated for {filename}: {len(code_response)} chars")

            return code_response

    except httpx.TimeoutException:
        raise Exception(f"Timeout generating {filename}. File may be too complex.")
    except Exception as e:
        logger.error(f"Code generation error for {filename}: {str(e)}")
        raise Exception(f"Failed to generate {filename}: {str(e)}")


def extract_code_from_response(response: str) -> str:
    """
    Extract clean code from AI response
    Enhanced for V4 responses
    """
    # Try to extract code between ``` markers with language
    code_pattern = r'```(?:\w+)?\s*\n(.*?)\n```'
    matches = re.findall(code_pattern, response, re.DOTALL)

    if matches:
        # Return the longest code block (usually the main one)
        longest = max(matches, key=len)
        cleaned = longest.strip()

        # Remove any leading/trailing blank lines
        lines = cleaned.split('\n')
        while lines and not lines[0].strip():
            lines.pop(0)
        while lines and not lines[-1].strip():
            lines.pop()

        return '\n'.join(lines)

    # If no code blocks found, check if response looks like code
    code_indicators = [
        'def ', 'class ', 'import ', 'from ', 
        'function ', 'const ', 'let ', 'var ',
        '<!DOCTYPE', '<html', '<?php',
        'package ', 'using ', '#include'
    ]

    if any(response.strip().startswith(indicator) or indicator in response[:100] for indicator in code_indicators):
        return response.strip()

    # Return as is if can't determine
    return response.strip()


async def generate_file_summary(generated_files: dict) -> str:
    """
    Generate a summary of all generated files
    """
    file_list = "\n".join([f"- {name}: {len(code)} chars" for name, code in generated_files.items()])

    summary = f"""# Project Generation Summary

## Files Generated: {len(generated_files)}

{file_list}

## Total Code: {sum(len(code) for code in generated_files.values())} characters

## Status: ✅ Complete
"""
    return summary