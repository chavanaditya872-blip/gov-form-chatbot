"""Create all required directories"""
from pathlib import Path

directories = [
    'static',
    'static/uploads',
    'static/generated_pdfs',
    'static/css',
    'static/js',
    'logs'
]

for directory in directories:
    Path(directory).mkdir(parents=True, exist_ok=True)
    print(f"✅ Created: {directory}")

print("\nAll directories created successfully!")