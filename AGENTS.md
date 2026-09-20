## Video Generation Tool Documentation

### Current Capabilities (Replicate-based as of 2025-09-15)
- Generate videos from image URLs + motion prompts using Replicate API
- Support for Replicate models (e.g., Stable Video Diffusion, Seedance)
- Process triplets of matching files across input directories
- Enhanced output with JSON, markdown, and logs per video
- Multi-model cost tracking (frame-based, prediction-based, time-based)
- **NEW: Flexible duration handling with automatic adjustment**
  - Support for both frame-based and seconds-based duration models
  - Automatic min/max constraint enforcement
  - Comprehensive adjustment reporting in ADJUSTMENTS.md

### Input System
Files must have matching names across three directories:
- `04.1.PROMPTS/name.txt` - Motion description text
- `04.2.LINKS/name.txt` - Image URL
- `04.3.NUM_FRAMES/name.txt` - Frame count (number)

### Output Structure
Each video generation creates:
- `{prompt_filename}.mp4` - The generated video (named after the prompt file)
- `VIDEO_REPORT.md` - Human-readable report with duration adjustment info
- `generation_payload.json` - Complete API request/response with duration config
- `generation.log` - Verbose generation log
- `source_*.txt` - Copies of input files
- `ADJUSTMENTS.md` - Report of all duration adjustments (if any were made)

### Profile Configuration

Profiles now require duration configuration:

```yaml
# Duration configuration (REQUIRED)
duration_type: frames|seconds  # How to interpret duration
fps: 24                        # Frames per second
duration_min: 30               # Minimum allowed value
duration_max: 100              # Maximum allowed value
duration_param_name: num_frames # API parameter name (e.g., 'duration', 'seconds')

# Model configuration
Model:
  endpoint: provider/model-name
  code-nickname: short-name

# Pricing configuration
pricing:
  cost_per_frame: 0.0001  # OR
  cost_per_second: 0.01   # OR
  cost_per_prediction: 0.25

# Generation parameters
params:
  resolution: "1080p"
  aspect_ratio: "16:9"
  # Other model-specific parameters
```

#### Duration Types:
- **frames**: Duration stays as frame count, clamped to min/max
- **seconds**: Frames converted to seconds (rounded up), then clamped

#### Automatic Adjustments:
- Values below `duration_min` are raised to minimum
- Values above `duration_max` are capped at maximum
- All adjustments are logged and reported

### Custom Path Configuration

Profiles can override default input and output paths:

```yaml
# Project name displayed in terminal output
project: "My Project Name"

# Custom paths (absolute paths recommended)
paths:
  input: "/path/to/custom/input/directory"   # Defaults to USER-FILES/04.INPUT/
  output: "/path/to/custom/output/directory" # Defaults to USER-FILES/05.OUTPUT/

# Model configuration
Model:
  endpoint: provider/model-name
  code-nickname: short-name

# Pricing configuration
pricing:
  cost_per_second: 0.01

start_image_url: start_image
end_image_url: end_image

# Duration configuration
duration_type: seconds
fps: 24
duration_min: 5
duration_max: 10
duration_param_name: duration

# Generation parameters
params:
  aspect_ratio: "16:9"
```

#### Path Behavior:
- **Input**: Uses custom directory directly (expects markdown files in that directory)
- **Output**: Creates timestamped subdirectory inside custom output path (e.g., `/custom/output/260118_120000/`)
- **Fallback**: If `paths` section is missing or fields are empty, uses USER-FILES/04.INPUT and USER-FILES/05.OUTPUT
- **Validation**: Non-existent custom paths cause immediate failure (fail-fast principle)

### Usage
```bash
source venv/bin/activate
python -m src.main
```

### API Service
- **Current**: Replicate (migrated from FAL on 2025-09-15)
- **Authentication**: REPLICATE_API_TOKEN in .env
- **Client**: ReplicateClient in src/api/client.py

## Agent Behaviour Rules

### General Behavior

- MUST: Ask for clarification when requirements are ambiguous
- MUST: Verify all changes work before confirming completion
- SHOULD: Run tests before committing code
- SHOULD: Provide clear explanations for complex changes
- SHOULD NOT: Make assumptions about file locations or project structure

### Error Handling

- MUST: Report errors with full context to the user
- MUST: Continue processing other items when individual items fail
- SHOULD: Suggest solutions when errors occur
- SHOULD: Validate inputs before processing
- SHOULD NOT: Silently ignore errors or warnings

## USER-FILES Protection Rules

- MUST: Never create files in USER-FILES/ without explicit permission
- MUST: Never delete files in USER-FILES/ without explicit permission  
- MUST: Never modify existing files in USER-FILES/ without explicit permission
- MUST: Never move or rename files in USER-FILES/ without explicit permission
- MUST: Never auto-archive or auto-organize files in USER-FILES/
- MUST: Leave input files exactly where they are after processing
- MUST: Ask "May I create/modify/delete/move [specific file] in USER-FILES?" before any operation
- SHOULD: Treat USER-FILES/ as external user data that you DO NOT manage
- SHOULD: Only read from USER-FILES/04.INPUT/ and write to USER-FILES/05.OUTPUT/
- SHOULD NOT: Use USER-FILES/07.TEMP/ when user says "save to temp" - use project root instead
- SHOULD NOT: Implement any "cleanup" or "archiving" features for USER-FILES

## Project Structure Rules

- MUST: Read inputs only from USER-FILES/04.INPUT/
- MUST: Write outputs only to USER-FILES/05.OUTPUT/ with timestamps
- MUST: Use YYMMDD_HHMMSS format for output directories
- SHOULD: Preserve input directory structure in outputs
- SHOULD: Store configurations in appropriate USER-FILES subdirectories

## Python Code Standards

- MUST: Use type hints for all function signatures
- MUST: Use pathlib.Path for file operations (not os.path)
- SHOULD: Keep functions under 50 lines
- SHOULD: Format with black and lint with ruff
- SHOULD: Add docstrings for all public functions

## Testing Standards

- MUST: Write tests for critical functionality
- SHOULD: Test happy paths and edge cases
- SHOULD: Mock external dependencies
- SHOULD: Keep tests fast and focused
- SHOULD NOT: Test implementation details

## API Integration

- MUST: Implement rate limiting for external APIs
- MUST: Set timeouts on all requests
- SHOULD: Add retry logic with exponential backoff
- SHOULD: Log API interactions for debugging
- SHOULD NOT: Hardcode API keys or secrets

## Configuration Management

- MUST: Use environment variables for sensitive data
- MUST: Validate configuration at startup
- SHOULD: Provide sensible defaults
- SHOULD: Separate tool config from processing profiles
- SHOULD: Support different environments (dev/test/prod)

## Dependency Management

- MUST: Pin exact versions in requirements.txt
- MUST: Use virtual environments
- SHOULD: Separate dev and production dependencies
- SHOULD: Document required environment variables
- SHOULD: Keep dependencies minimal

## Error Recovery

- MUST: Log errors with full context
- MUST: Provide user-friendly error messages
- SHOULD: Support recovery from partial failures
- SHOULD: Create detailed failure reports
- SHOULD NOT: Stop entire process for single item failures

## File Processing

- MUST: Never modify original input files
- MUST: Never move input files after processing
- MUST: Create timestamped output directories
- MUST: Input files stay in USER-FILES/04.INPUT/ permanently
- SHOULD: Show progress for long operations
- SHOULD: Support dry-run mode
- SHOULD: Process files in configurable batches
- SHOULD NOT: Auto-archive processed files to USER-FILES/06.DONE/

---

## History

The chronological record (development notes, test results, implementation
notes, migration history) moved to [`docs/HISTORY.md`](docs/HISTORY.md) — it is
not loaded every turn. Read it on demand.
