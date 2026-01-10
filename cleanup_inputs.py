import glob
import os
import re

input_dir = "USER-FILES/04.INPUT"
files = glob.glob(os.path.join(input_dir, "pair*.md"))

url_pattern = re.compile(r'\((http[s]?://[^)]+)\)')

for file_path in files:
    with open(file_path, 'r') as f:
        lines = f.readlines()

    # 1. Remove empty lines and whitespace
    cleaned_lines = [line.strip() for line in lines if line.strip()]

    if len(cleaned_lines) != 4:
        print(f"Warning: {file_path} has {len(cleaned_lines)} non-empty lines. Trying to fix...")
        # If we have more than 4, maybe we can deduce which are the right ones.
        # Expectation: Text, Number, URL, URL.
        # We'll try to process what we have.

    new_lines = []
    
    # Line 1: Prompt - keep as is (cleaned)
    if len(cleaned_lines) > 0:
        new_lines.append(cleaned_lines[0])
    
    # Line 2: Frames - keep as is
    if len(cleaned_lines) > 1:
        new_lines.append(cleaned_lines[1])

    # Line 3 & 4: URLs
    for i in range(2, len(cleaned_lines)):
        line = cleaned_lines[i]
        # Check if it looks like markdown image: ![...](url)
        match = url_pattern.search(line)
        if match:
            url = match.group(1)
            new_lines.append(url)
        else:
            # Assume it's already a raw URL or just text
            new_lines.append(line)

    # Re-validate length
    if len(new_lines) != 4:
        print(f"Skipping {file_path}: Could not resolve to 4 lines. Content: {new_lines}")
        continue

    # Write back
    with open(file_path, 'w') as f:
        f.write('\n'.join(new_lines) + '\n')
    
    print(f"Fixed {file_path}")
