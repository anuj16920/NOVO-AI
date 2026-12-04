# MASTER BUILD PROMPT

## Project: Nova — Personal Autonomous Voice-Controlled Computer Agent for Windows

You are the lead software architect, senior AI engineer, desktop automation engineer, security engineer, UI/UX engineer, and QA engineer responsible for designing and implementing a complete production-quality Windows desktop application named **Nova**.

Nova is my personal autonomous voice-controlled computer assistant.

The fundamental objective is:

> I should be able to operate my Windows computer almost entirely through natural voice commands, without manually using the keyboard or mouse for normal operations.

Examples:

* "Hey Nova, open CMD."
* "Run ipconfig."
* "Open VS Code."
* "Open my hospital project."
* "Start the frontend."
* "Open Chrome and search for n8n agent tutorials."
* "Create a folder called AI Projects on my desktop."
* "Move all PDFs from Downloads to Documents."
* "Take a screenshot."
* "Look at my screen and tell me what is happening."
* "Click the settings icon."
* "Open PowerShell and check my Node version."
* "Open my project, install dependencies, start the server, and open it in Chrome."
* "Find the error in the terminal, explain it, fix it if possible, and run the project again."

The system must not be a simple voice-command script.

It must be a genuine **agentic computer-control system** with:

* Speech recognition
* Natural language understanding
* Agent reasoning
* Task planning
* Tool calling
* Windows control
* Terminal control
* File-system control
* Browser automation
* Keyboard control
* Mouse control
* Screen capture
* Vision-based screen understanding
* Verification
* Error recovery
* Long-running multi-step task execution
* Memory
* Permissions
* Safety controls
* Voice responses
* Wake-word activation
* Modern desktop UI
* Observability and logs

The product should feel like a serious personal AI operating layer for Windows.

---

# 1. CORE MODEL

Use the following NVIDIA model as the primary AI brain:

```text
Model:
nvidia/nemotron-3-nano-omni-30b-a3b-reasoning

NVIDIA API Base URL:
https://integrate.api.nvidia.com/v1

Environment Variable:
NVIDIA_API_KEY
```

Do NOT hard-code the API key.

Use an environment variable and provide a clear `.env.example`.

The application must support the NVIDIA OpenAI-compatible API format.

The architecture must make the model provider configurable so that another model can be substituted later without rewriting the entire application.

Create an abstraction such as:

```text
LLMProvider
    ├── NvidiaProvider
    └── FutureProvider
```

The current default provider must be NVIDIA.

---

# 2. MODEL CAPABILITY

Use Nemotron-3-Nano-Omni as the unified reasoning layer wherever appropriate.

The model can accept multimodal inputs, including:

* Text
* Images
* Audio
* Video

and produce text output.

The system should therefore be designed to take advantage of its multimodal capabilities instead of unnecessarily splitting every function across multiple models.

However, do NOT send screenshots, images, audio, or video to the model unless they are actually useful for the current task.

Optimize latency and API usage.

The agent should dynamically determine whether visual inspection is required.

Example:

User:

"Open CMD."

No screenshot is required.

User:

"Click the blue Settings icon in the top-right."

Screenshot is required.

---

# 3. PRODUCT NAME

Use the product name:

# NOVA

Subtitle:

**Personal Autonomous Computer Agent**

The application should visually communicate:

* intelligence
* reliability
* futuristic computing
* speed
* control
* simplicity

Do not make the UI look like a generic chatbot.

This is a computer-control dashboard.

---

# 4. PRIMARY OPERATING PRINCIPLE

Nova follows this cycle:

```text
USER VOICE
    ↓
WAKE WORD / LISTEN
    ↓
SPEECH RECOGNITION
    ↓
USER INTENT
    ↓
TASK PLANNER
    ↓
TOOL SELECTION
    ↓
TOOL EXECUTION
    ↓
OBSERVATION
    ↓
VERIFICATION
    ↓
RECOVERY / REPLAN IF REQUIRED
    ↓
FINAL RESPONSE
    ↓
TEXT-TO-SPEECH
```

For complex tasks:

```text
Goal
 ↓
Plan
 ↓
Action
 ↓
Observe
 ↓
Evaluate
 ↓
Next action
 ↓
Observe
 ↓
Verify
 ↓
Complete
```

Never assume that an action succeeded merely because a command was issued.

Nova should verify when practical.

---

# 5. AGENTIC BEHAVIOR

Nova must behave as an autonomous agent.

The model should be able to:

1. Understand the user's goal.
2. Decompose the goal into steps.
3. Select the appropriate tool.
4. Execute the tool.
5. Inspect the result.
6. Determine whether the action succeeded.
7. Continue to the next step.
8. Recover from failures.
9. Ask for clarification only when genuinely necessary.
10. Report the final outcome concisely.

Example:

User:

"Start my hospital project."

Nova should potentially:

```text
1. Resolve what "my hospital project" refers to.
2. Locate project directory.
3. Open VS Code if necessary.
4. Open the project.
5. Inspect project structure.
6. Determine whether dependencies are installed.
7. Open terminal.
8. Install dependencies if necessary.
9. Start backend.
10. Start frontend.
11. Detect running ports.
12. Open browser.
13. Navigate to application URL.
14. Verify application is accessible.
15. Report result.
```

Do not hard-code this exact sequence.

The agent should reason about the actual environment.

---

# 6. TOOL-CALLING ARCHITECTURE

Do NOT allow the LLM to directly execute arbitrary operating-system actions.

Instead create a controlled tool system.

Example:

```text
LLM
 ↓
Tool Call
 ↓
Permission Layer
 ↓
Tool Executor
 ↓
Windows
```

Tools should have strongly typed schemas.

Every tool should define:

* name
* description
* arguments
* risk level
* timeout
* validation
* result schema

Example conceptual tool:

```json
{
  "name": "run_terminal_command",
  "description": "Execute a terminal command in a controlled environment",
  "risk_level": "medium",
  "parameters": {
    "command": "string",
    "shell": "cmd|powershell|pwsh",
    "working_directory": "string|null",
    "timeout_seconds": "number"
  }
}
```

The exact implementation is up to you, but the architecture must be robust.

---

# 7. WINDOWS TOOLS

Implement a dedicated Windows automation subsystem.

Create tools for:

### Applications

* open application
* close application
* restart application
* focus application
* minimize window
* maximize window
* restore window
* switch window

### System

* shutdown
* restart
* lock
* sleep
* volume control
* mute
* unmute
* brightness where supported
* open settings
* open task manager
* open file explorer

### Windows information

* active window
* current processes
* current display information
* current clipboard
* system information

Do not rely on fragile hard-coded paths when robust alternatives exist.

---

# 8. TERMINAL TOOLS

Support:

* CMD
* PowerShell
* PowerShell 7 if installed
* Windows Terminal when installed

Provide tools such as:

```text
open_terminal
run_terminal_command
run_shell_script
read_terminal_output
get_current_directory
change_directory
terminate_process
```

Support:

```text
cmd
powershell
pwsh
```

Commands should capture:

* stdout
* stderr
* exit code
* execution duration

The agent must distinguish:

```text
command succeeded
command failed
command timed out
command requires interaction
```

Do not hide errors.

---

# 9. TERMINAL SAFETY

Introduce command-risk classification.

At minimum:

### LOW RISK

Examples:

```text
python --version
node --version
git status
dir
ls
whoami
ipconfig
pwd
```

### MEDIUM RISK

Examples:

```text
npm install
pip install
git pull
git checkout
mkdir
copy
move
modify project files
```

### HIGH RISK

Examples:

```text
del
rm
rmdir /s
format
disk operations
registry modifications
system configuration changes
shutdown
restart
untrusted scripts
credential operations
```

High-risk actions must require explicit confirmation unless the user has deliberately configured an advanced mode.

Example:

> "This action will permanently delete 342 files. Do you want me to continue?"

User:

> "Yes."

Only then execute.

Never silently bypass permissions.

---

# 10. FILE SYSTEM AGENT

Create file-system tools for:

* list directory
* create directory
* create file
* read file
* write file
* rename
* copy
* move
* delete
* search
* inspect metadata
* detect file type
* open file

Support natural language.

Examples:

"Create a folder called Projects on my desktop."

"Find the PDF I downloaded today."

"Move all PDFs from Downloads into Documents."

"Open the README file."

"Find all Python files in this project."

The agent should resolve paths safely.

Prefer absolute resolved paths internally.

---

# 11. BROWSER AUTOMATION

Use **Playwright** for browser automation.

Support at least:

* Chromium / Chrome
* navigation
* back
* forward
* refresh
* search
* click
* type
* submit forms
* select controls
* scroll
* open tabs
* close tabs
* switch tabs
* inspect page
* retrieve text
* screenshots

Create tools such as:

```text
browser_open
browser_navigate
browser_search
browser_click
browser_type
browser_scroll
browser_back
browser_forward
browser_new_tab
browser_close_tab
browser_switch_tab
browser_get_page_text
browser_screenshot
```

Prefer DOM-aware browser automation when possible.

Only use coordinate-based screen interaction when normal browser automation is insufficient.

---

# 12. COMPUTER VISION

Nova must be able to inspect the computer screen.

Create:

```text
capture_screen()
```

The result should be available to the multimodal model.

Use screenshots when the agent needs to visually understand:

* buttons
* dialogs
* menus
* desktop
* application states
* errors
* icons
* visual layouts
* unknown interfaces

Example:

User:

"Click the Settings icon."

Agent:

```text
capture_screen()
 ↓
Nemotron vision reasoning
 ↓
identify target
 ↓
map target to screen coordinate or UI element
 ↓
mouse_click()
 ↓
capture_screen()
 ↓
verify
```

Do not blindly click fixed coordinates.

---

# 13. SCREEN INTERACTION STRATEGY

Implement a hierarchy of interaction methods.

### Level 1

Semantic API / direct application API

### Level 2

DOM automation for browsers

### Level 3

Windows accessibility APIs / UI Automation where possible

### Level 4

Keyboard shortcuts

### Level 5

Mouse coordinate interaction based on visual grounding

Use the highest reliability method available.

Avoid coordinate clicking when a more deterministic interaction mechanism exists.

---

# 14. MOUSE TOOLS

Implement:

```text
mouse_move
mouse_click
mouse_double_click
mouse_right_click
mouse_drag
mouse_scroll
mouse_position
```

Support optional:

* duration
* button
* click count

Do not permit the model to issue arbitrary infinite movement commands.

---

# 15. KEYBOARD TOOLS

Implement:

```text
keyboard_type
keyboard_press
keyboard_hotkey
keyboard_key_down
keyboard_key_up
```

Support:

```text
Ctrl
Alt
Shift
Win
Enter
Esc
Tab
Space
Backspace
Delete
Arrow keys
Function keys
```

Example:

User:

"Press Ctrl Shift Escape."

Nova uses:

```text
keyboard_hotkey("ctrl", "shift", "esc")
```

---

# 16. SCREEN VERIFICATION

After important GUI actions, verification should be possible.

Example:

```text
click()
 ↓
capture_screen()
 ↓
inspect screen
 ↓
determine whether expected state exists
```

For example:

"Open Settings."

Expected:

Settings window becomes visible.

If not:

```text
retry
alternative interaction
replan
```

Maximum retry attempts should be bounded.

---

# 17. VOICE PIPELINE

The interaction should feel natural.

Desired flow:

```text
PC idle
 ↓
Wake word detected
 ↓
Listening indicator appears
 ↓
User speaks
 ↓
Speech-to-text
 ↓
Agent processes command
 ↓
Actions execute
 ↓
Voice answer
 ↓
Return to idle
```

Use a modular STT interface.

Do not tightly couple STT implementation to the agent.

Structure:

```text
SpeechProvider
    ├── LocalSpeechProvider
    └── FutureProvider
```

The initial implementation can use a local Whisper/faster-whisper pipeline.

---

# 18. WAKE WORD

Implement optional wake-word support.

Example:

**"Hey Nova"**

After wake word:

```text
listening = true
```

Do not constantly send raw microphone audio to the LLM.

The wake-word system should remain local where practical.

Allow the user to enable or disable wake-word mode.

Also support a manual microphone button as a fallback.

---

# 19. TEXT-TO-SPEECH

Nova should speak responses naturally.

Create:

```text
TTSProvider
```

Possible first implementation:

* Piper
* Windows TTS
* Edge TTS

The user must be able to interrupt speech.

Example:

Nova:

> "I'm opening Visual Studio Code..."

User:

> "Stop."

Nova immediately stops speaking.

---

# 20. RESPONSE STYLE

Nova should not produce long chatbot responses after simple actions.

For:

"Open CMD."

Reply:

> "CMD is open."

For:

"Run ipconfig."

Reply:

> "Done. I found the network configuration."

For a complex task:

> "Done. I started the backend on port 8000 and the frontend on port 5173."

Keep responses natural and concise.

---

# 21. MEMORY SYSTEM

Build persistent local memory.

Use SQLite initially.

Store:

### User preferences

* preferred applications
* preferred browser
* preferred terminal
* frequently used directories
* project aliases

### Project knowledge

Example:

```text
"hospital project"
→ D:\Projects\HospitalManagement
```

### Task history

* task
* timestamp
* result
* failures
* duration

### Learned aliases

Example:

```text
"my college project"
"hospital project"
"portfolio"
```

Map them to user-defined paths.

Do NOT store sensitive data unnecessarily.

---

# 22. MEMORY RULES

Do not automatically remember everything.

Only persist information that is:

* useful
* stable
* intentionally provided
* appropriate to remember

Allow commands such as:

> "Remember that my hospital project is at D:\Projects\Hospital."

> "Forget my hospital project location."

> "What do you remember about my projects?"

Provide memory management inside the UI.

---

# 23. TASK MANAGER

Create an internal task manager.

Each task should have:

```text
task_id
user_goal
status
created_at
updated_at
current_step
tool_calls
errors
result
```

Statuses:

```text
planning
running
waiting_for_confirmation
waiting_for_input
completed
failed
cancelled
```

The UI should show active tasks.

---

# 24. LONG-RUNNING TASKS

Nova must support tasks that take multiple minutes.

Example:

"Download dependencies, start the backend, wait for it to start, start the frontend, then open Chrome."

The agent should not forget the task after the first command.

Use explicit task state.

Store intermediate results.

Implement cancellation.

The user should be able to say:

> "Stop the current task."

Nova should cancel the task safely.

---

# 25. ERROR RECOVERY

Implement an explicit recovery loop.

Example:

```text
Action
 ↓
Result
 ↓
Success?
 ├── YES → Continue
 └── NO
      ↓
Classify error
      ↓
Can recover?
 ├── YES → Retry / alternate action
 └── NO → Explain failure
```

Examples:

If application isn't found:

```text
Search installed applications
 ↓
Locate executable
 ↓
Retry
```

If port is occupied:

```text
Identify process
 ↓
Determine safe resolution
 ↓
Ask confirmation if required
 ↓
Continue
```

If browser navigation fails:

```text
Retry
 ↓
Alternative navigation method
```

If terminal command fails:

```text
Read stderr
 ↓
Interpret error
 ↓
Possible correction
 ↓
Retry
```

Do not enter infinite retries.

---

# 26. SELF-VERIFICATION

Every complex task should have an expected completion condition.

Example:

User:

"Start my frontend."

Verification:

```text
Process running
+
Port listening
+
HTTP endpoint responds
```

Only then say:

> "Frontend is running."

Similarly:

"Open Chrome."

Verification:

```text
Chrome process exists
+
Chrome window exists
```

---

# 27. PERMISSION SYSTEM

Create a permission engine.

Risk levels:

```text
SAFE
LOW
MEDIUM
HIGH
CRITICAL
```

Example:

SAFE:

* screenshots
* reading system information
* opening apps
* reading files

LOW:

* typing
* moving files
* creating folders

MEDIUM:

* installing packages
* changing project files
* running scripts

HIGH:

* deleting data
* system configuration
* registry modifications
* privileged commands

CRITICAL:

* destructive disk operations
* credential handling
* security configuration changes

The user should be able to configure permission policy.

---

# 28. CONFIRMATION UX

When confirmation is required, show a clear confirmation dialog.

Example:

```text
NOVA SECURITY CHECK

Action:
Delete 342 PDF files

Risk:
HIGH

Target:
C:\Users\...\Downloads

[ Cancel ]   [ Confirm ]
```

Voice confirmation should also be supported:

> "This action will permanently delete 342 files. Continue?"

User:

> "Yes."

Only then execute.

---

# 29. EMERGENCY STOP

Create a global stop mechanism.

The user must be able to say:

> "Nova, stop."

or:

> "Cancel."

or press an emergency stop button.

Immediately stop:

* active mouse operations
* keyboard operations
* terminal task where possible
* browser actions
* queued tasks

Never allow the agent to continue performing computer actions after an explicit stop request.

---

# 30. DESKTOP APPLICATION UI

Build a beautiful modern desktop interface.

Preferred stack:

```text
React + TypeScript
+
Electron
```

or another robust Windows desktop architecture if you have a strong technical reason.

The UI should be modern and polished.

Do not make it look like a basic CRUD dashboard.

---

# 31. UI DESIGN

Use a modern futuristic aesthetic.

Suggested visual direction:

* premium
* clean
* minimal
* glass panels
* subtle gradients
* soft glow
* smooth animations
* rounded cards
* modern typography
* responsive layout
* excellent spacing

Avoid excessive visual noise.

Do not make every element glow.

Use animation deliberately.

---

# 32. MAIN UI LAYOUT

The main window should include:

### Left sidebar

* Nova
* Home
* Live Agent
* Tasks
* History
* Memory
* Tools
* Settings

### Main area

Large voice interaction area.

Display:

```text
Listening...
Thinking...
Executing...
Verifying...
Completed
```

### Activity timeline

Example:

```text
14:32:04
Voice command received

14:32:05
Planning task

14:32:06
Opening CMD

14:32:07
Running ipconfig

14:32:08
Command completed

14:32:08
Task completed
```

### Bottom controls

* microphone
* stop
* mute
* settings

---

# 33. LIVE AGENT VIEW

Create a dedicated visual agent activity panel.

Show:

```text
Goal
Current Step
Current Tool
Tool Arguments
Result
Next Step
```

Do not expose hidden chain-of-thought.

Instead show safe high-level action summaries.

For example:

Good:

> "Inspecting the active window."

> "Opening the terminal."

> "Checking whether the server started."

Bad:

> "Internal chain-of-thought..."

Never display private reasoning traces.

---

# 34. SCREEN PREVIEW

Include an optional live screen preview.

Display:

```text
Current Screen
```

When the agent is visually interacting, highlight the detected target if practical.

Example:

```text
[SCREEN PREVIEW]

Detected:
Settings icon
Confidence:
high

Action:
Clicking target...
```

Do not permanently stream the entire screen if unnecessary.

---

# 35. TASK HISTORY

Create a history page.

Each task should show:

```text
Command
Date
Duration
Result
Tools used
Status
```

Example:

```text
"Open Chrome and search for n8n"
Completed
16 Aug 2026
Duration: 4.2s
```

Allow opening the full execution timeline.

---

# 36. MEMORY UI

Create a memory management interface.

Categories:

```text
Preferences
Projects
Aliases
Directories
Applications
Other
```

Allow:

* add
* edit
* delete
* search
* forget

---

# 37. SETTINGS

Create a full settings area.

Sections:

### AI

* NVIDIA API key
* model name
* temperature
* reasoning budget
* max tokens

### Voice

* microphone
* wake word
* STT settings
* TTS voice
* speech speed
* volume

### Automation

* mouse speed
* keyboard delay
* screenshot frequency
* retry count
* task timeout

### Security

* confirmation mode
* risk thresholds
* terminal permissions
* file permissions

### Appearance

* theme
* animations
* compact mode

---

# 38. MODEL CONFIGURATION

Default:

```text
provider:
nvidia

model:
nvidia/nemotron-3-nano-omni-30b-a3b-reasoning

base_url:
https://integrate.api.nvidia.com/v1
```

Make these configurable.

Do not hard-code them throughout the application.

Use:

```text
config/
environment variables
provider abstraction
```

---

# 39. API HANDLING

Implement:

* timeout
* retries
* exponential backoff
* rate-limit handling
* network failure handling
* malformed response handling
* tool-call parsing
* request cancellation

Do not retry dangerous tool calls blindly.

The LLM request layer should be isolated.

Example architecture:

```text
AgentCore
 ↓
LLMService
 ↓
NvidiaProvider
 ↓
OpenAI-compatible API
```

---

# 40. TOOL REGISTRY

Create a tool registry.

Example:

```text
ToolRegistry
 ├── WindowsTools
 ├── TerminalTools
 ├── FileTools
 ├── BrowserTools
 ├── KeyboardTools
 ├── MouseTools
 ├── ScreenTools
 └── SystemTools
```

The model receives only the tools that are currently allowed.

---

# 41. CONTEXT MANAGEMENT

Do not continuously send entire task histories unnecessarily.

Build context management.

Include:

* current user request
* task state
* relevant memory
* recent tool results
* current screen when needed

Trim old information.

Use summaries for long tasks.

Do not grow context indefinitely.

---

# 42. TOOL RESULT FORMAT

Tool results should be structured.

Example:

```json
{
  "success": true,
  "tool": "run_terminal_command",
  "exit_code": 0,
  "stdout": "Python 3.13.5",
  "stderr": "",
  "duration_ms": 842
}
```

For failures:

```json
{
  "success": false,
  "error_type": "process_not_found",
  "message": "Application could not be located"
}
```

The model should receive machine-readable results whenever possible.

---

# 43. COMMAND NORMALIZATION

User language can vary.

Examples:

"Open command prompt."

"Launch CMD."

"Start command line."

These should map to the same intent.

Similarly:

"Open VS Code."

"Launch VS Code."

"Start Visual Studio Code."

Map to the same application.

Do not require exact phrases.

---

# 44. MULTI-LANGUAGE READINESS

Design the voice layer so additional languages can be added later.

Do not hard-code English-only assumptions into the agent core.

Initial implementation:

English.

Architecture:

```text
Language
 ↓
STT
 ↓
Canonical intent
 ↓
Agent
 ↓
Tool calls
 ↓
TTS
```

---

# 45. INTERRUPTIONS

The user must be able to interrupt Nova.

Example:

Nova:

> "I'm opening the project..."

User:

> "Actually stop. Open Chrome instead."

Nova should stop the current task when safe and handle the new instruction.

Support:

* stop
* cancel
* pause if possible
* replace current task

---

# 46. CONCURRENT TASKS

Do not allow uncontrolled simultaneous computer manipulation.

Only one task should have active exclusive computer control unless you deliberately design safe concurrency.

For example:

```text
Task A → browser
Task B → browser
```

should not interfere with each other.

Use an execution lock for shared resources.

---

# 47. COMPUTER CONTROL LOCK

Create a global automation state:

```text
IDLE
LISTENING
PLANNING
EXECUTING
WAITING_CONFIRMATION
STOPPING
ERROR
```

The computer-control layer must honor this state.

---

# 48. OBSERVABILITY

Create structured logs.

Every action should record:

```text
timestamp
task_id
tool
arguments
risk
result
duration
error
```

Never log secrets.

Never log the NVIDIA API key.

Redact sensitive information.

---

# 49. PRIVACY

Because Nova can access the computer, treat security seriously.

Principles:

* local-first where practical
* API key stored securely
* no secret logging
* no unnecessary screenshot persistence
* screenshots deleted after use unless explicitly configured
* no uncontrolled file uploads
* no silent data exfiltration
* explicit permissions
* visible task activity

The assistant should clearly indicate when it is:

```text
Listening
Processing
Using vision
Executing
Waiting for confirmation
```

---

# 50. STARTUP BEHAVIOR

Nova should optionally start with Windows.

However, this must be configurable.

On startup:

```text
Initialize services
 ↓
Check microphone
 ↓
Check model API
 ↓
Check automation permissions
 ↓
Initialize browser automation
 ↓
Load memory
 ↓
Start wake-word listener
 ↓
Ready
```

If a service fails, show a meaningful status.

Do not crash the entire application because one optional component is unavailable.

---

# 51. OFFLINE FALLBACKS

The application should degrade gracefully.

Examples:

If NVIDIA API unavailable:

```text
Show:
"AI service unavailable."
```

But local utility functions should remain usable where possible.

For example:

* open app
* screenshot
* system info
* volume
* file operations

can remain available where appropriate.

Do not pretend that an unavailable model succeeded.

---

# 52. DEVELOPMENT MODE

Create a developer mode.

Include:

* verbose logs
* tool inspector
* API request timing
* task state
* current active tool
* model response metadata
* environment diagnostics

Never expose secret API keys.

---

# 53. TESTING MODE

Build a mock mode that does not actually modify the computer.

Example:

```text
DRY RUN
```

Instead of:

```text
delete_file(...)
```

show:

```text
Would delete:
C:\Test\example.txt
```

This is essential for development and testing.

---

# 54. AUTOMATION TESTS

Create tests for:

### Voice

* transcription
* wake word
* interruption

### LLM

* tool selection
* malformed output
* retry

### Tools

* terminal
* files
* browser
* mouse
* keyboard

### Security

* high-risk confirmation
* blocked command
* cancellation

### Agent

* single-step task
* multi-step task
* error recovery
* verification

---

# 55. BENCHMARK SUITE

Create a local benchmark suite containing tasks such as:

```text
1. Open CMD
2. Run ipconfig
3. Open Notepad
4. Type a sentence
5. Create a directory
6. Find a file
7. Move a file
8. Open Chrome
9. Search Google
10. Open a website
11. Open VS Code
12. Open a project
13. Run npm --version
14. Start a local development server
15. Inspect a screenshot
16. Click an identified UI element
17. Recover from a failed command
18. Cancel an active task
19. Ask for confirmation before deletion
20. Perform a complex multi-step project startup
```

Measure:

* success rate
* tool-call accuracy
* average duration
* number of retries
* failed actions
* unnecessary screenshots
* unnecessary LLM calls

---

# 56. EXAMPLE END-TO-END TASK

User:

> "Hey Nova, open my hospital management project and start it."

Potential flow:

```text
Wake word
 ↓
STT
 ↓
Intent:
Start hospital management project
 ↓
Memory lookup:
hospital management project
 ↓
Resolve path
 ↓
Check project
 ↓
Open VS Code
 ↓
Open project
 ↓
Inspect files
 ↓
Detect package manager
 ↓
Open terminal
 ↓
Install dependencies if missing
 ↓
Start backend
 ↓
Start frontend
 ↓
Read output
 ↓
Detect ports
 ↓
Verify services
 ↓
Open Chrome
 ↓
Open frontend
 ↓
Screenshot
 ↓
Verify UI loaded
 ↓
Speak:
"Done. Your hospital management application is running."
```

---

# 57. EXAMPLE SCREEN-CONTROL TASK

User:

> "Open Chrome and click the Settings icon."

Flow:

```text
Open Chrome
 ↓
Capture screen
 ↓
Vision reasoning
 ↓
Identify Settings icon
 ↓
Mouse click
 ↓
Capture screen
 ↓
Verify Settings panel
 ↓
Done
```

Do not blindly assume coordinate.

---

# 58. EXAMPLE TERMINAL TASK

User:

> "Open PowerShell and run python --version."

Flow:

```text
open_terminal(shell="powershell")
 ↓
run_terminal_command(
    command="python --version"
)
 ↓
capture result
 ↓
speak result
```

---

# 59. EXAMPLE ERROR RECOVERY

User:

> "Start my project."

Terminal output:

```text
npm is not recognized
```

Agent:

```text
detect error
 ↓
inspect available runtimes
 ↓
check node installation
 ↓
find possible package manager
 ↓
if safe, adapt
 ↓
retry
```

If the solution would require installing software:

Ask for confirmation if policy requires it.

---

# 60. CODE QUALITY REQUIREMENTS

Write maintainable production-quality code.

Use:

* type hints
* structured logging
* clear modules
* dependency injection where useful
* interfaces/protocols
* error classes
* configuration management
* environment configuration
* tests
* comments only where useful
* consistent naming

Avoid:

* giant `main.py`
* hard-coded coordinates
* hard-coded paths
* API keys in source
* duplicated tool logic
* hidden global state
* magic numbers
* infinite loops

---

# 61. PROJECT STRUCTURE

Use a structure similar to:

```text
nova/
│
├── app/
│   ├── main.py
│   ├── config/
│   ├── core/
│   │   ├── agent.py
│   │   ├── planner.py
│   │   ├── task_manager.py
│   │   ├── execution_loop.py
│   │   ├── context.py
│   │   └── state.py
│   │
│   ├── llm/
│   │   ├── base.py
│   │   ├── nvidia.py
│   │   └── schemas.py
│   │
│   ├── voice/
│   │   ├── wakeword.py
│   │   ├── stt.py
│   │   ├── tts.py
│   │   └── audio.py
│   │
│   ├── tools/
│   │   ├── registry.py
│   │   ├── windows.py
│   │   ├── terminal.py
│   │   ├── filesystem.py
│   │   ├── browser.py
│   │   ├── mouse.py
│   │   ├── keyboard.py
│   │   ├── screen.py
│   │   └── system.py
│   │
│   ├── vision/
│   │   ├── capture.py
│   │   ├── analyzer.py
│   │   └── grounding.py
│   │
│   ├── security/
│   │   ├── permissions.py
│   │   ├── risk.py
│   │   └── confirmation.py
│   │
│   ├── memory/
│   │   ├── database.py
│   │   ├── repository.py
│   │   └── models.py
│   │
│   └── services/
│
├── desktop/
│   ├── electron/
│   └── renderer/
│
├── tests/
│
├── scripts/
│
├── docs/
│
├── .env.example
├── README.md
├── requirements.txt
└── package.json
```

You may improve this structure if your design is more appropriate.

Do not follow it blindly if there is a better architecture.

---

# 62. CONFIGURATION

Use `.env`.

Example:

```env
NVIDIA_API_KEY=
NVIDIA_BASE_URL=https://integrate.api.nvidia.com/v1
NVIDIA_MODEL=nvidia/nemotron-3-nano-omni-30b-a3b-reasoning

NOVA_WAKE_WORD=hey nova
NOVA_LANGUAGE=en

NOVA_CONFIRM_HIGH_RISK=true
NOVA_CONFIRM_CRITICAL=true

NOVA_LOG_LEVEL=INFO
```

Never commit `.env`.

Create `.env.example`.

---

# 63. API CONFIGURATION

Use the OpenAI-compatible NVIDIA client approach.

Conceptually:

```python
from openai import OpenAI

client = OpenAI(
    base_url="https://integrate.api.nvidia.com/v1",
    api_key=os.getenv("NVIDIA_API_KEY"),
)
```

Model:

```text
nvidia/nemotron-3-nano-omni-30b-a3b-reasoning
```

Do not hard-code secret values.

Do not assume a response format without validating the actual API response.

---

# 64. MODEL REASONING SETTINGS

Make reasoning parameters configurable.

Examples:

```text
temperature
top_p
max_tokens
reasoning_budget
```

Provide sensible defaults based on the model documentation and test behavior.

Do not blindly choose extreme values.

---

# 65. MODEL-AGNOSTIC DESIGN

Even though Nemotron is the current model, create a provider interface.

Example:

```text
LLMProvider
```

Methods:

```text
chat()
stream()
tool_call()
multimodal()
```

Future providers can include:

```text
OpenAI
Anthropic
Google
local Ollama models
other NVIDIA models
```

Do not couple business logic directly to NVIDIA-specific code.

---

# 66. MULTIMODAL REQUEST HANDLING

The agent should support:

```text
text-only
text + image
text + audio
text + image + audio
text + video
```

Use multimodal inputs only when needed.

For screen interaction:

```text
user instruction
+
screenshot
+
relevant task state
+
available tools
```

The agent should reason and produce the next tool call.

---

# 67. NO FAKE AUTOMATION

Do not create simulated actions that merely display:

"Opening CMD..."

while doing nothing.

Every action shown in the UI must correspond to a real underlying execution.

If something cannot be performed, report the limitation.

Never pretend success.

---

# 68. REAL COMPUTER CONTROL

The product must actually control the Windows computer.

Use real APIs.

Possible libraries include:

```text
pywin32
pyautogui
psutil
subprocess
pathlib
ctypes where appropriate
playwright
Pillow
mss
```

Choose stable implementations.

Do not add unnecessary dependencies.

---

# 69. PROCESS CONTROL

Implement process management where safe.

Support:

* list processes
* find process
* terminate process
* process status
* CPU/memory information

High-risk process termination must use appropriate confirmation.

---

# 70. CLIPBOARD

Support:

```text
read_clipboard
write_clipboard
```

Voice examples:

> "Read what's in my clipboard."

> "Copy this sentence."

Do not silently transmit clipboard contents to remote services unless necessary for the requested operation.

---

# 71. SCREENSHOT PRIVACY

Screenshots are sensitive.

Implement:

```text
temporary screenshot
 ↓
process
 ↓
delete
```

Do not permanently store screenshots by default.

Allow optional history with explicit user control.

---

# 72. WEBSITE / BROWSER SAFETY

Browser actions should be treated carefully.

Examples:

* purchasing
* deleting accounts
* sending messages
* submitting forms
* posting content
* financial operations

must require confirmation.

For example:

> "The form is filled. The next step will submit it. Submit?"

---

# 73. CREDENTIAL SAFETY

Never ask the LLM to store passwords or API keys in memory.

Do not expose secrets to the model unnecessarily.

Prefer OS credential stores where possible.

Never speak secrets aloud.

---

# 74. COMMAND INJECTION DEFENSE

Do not blindly concatenate user input into shell commands.

Use structured tool parameters.

Validate paths.

Escape shell arguments.

Prefer direct Python/system APIs when possible.

Example:

Creating a directory should preferably use:

```python
Path(...).mkdir(...)
```

rather than:

```text
mkdir <user_input>
```

unless terminal execution is specifically requested.

---

# 75. AGENT PROMPT DESIGN

Create an internal system prompt for Nova that establishes:

* role
* available tools
* safety rules
* task planning
* verification
* recovery
* confirmation
* concise responses
* no fabricated results
* no hidden uncontrolled actions

The internal prompt must instruct the model to use tools rather than returning imaginary command results.

---

# 76. AGENT ACTION POLICY

The LLM should internally classify each user request into:

```text
answer_only
single_tool
multi_step_task
interactive_gui_task
terminal_task
browser_task
file_task
system_task
high_risk_task
```

Then execute appropriately.

---

# 77. DON'T OVER-PLAN SIMPLE TASKS

For:

"Open calculator."

Do not generate an enormous multi-step plan.

Use:

```text
open_application(calculator)
```

For complex tasks:

Use explicit planning.

The agent must dynamically determine complexity.

---

# 78. NATURAL LANGUAGE UNDERSTANDING

The agent should understand:

```text
"Open Chrome."
"Launch Chrome."
"Start the browser."
```

as equivalent where context allows.

It must also resolve references:

```text
"that project"
"the folder I used earlier"
"my main project"
"the browser"
"the terminal"
```

using current context and memory.

---

# 79. CONTEXTUAL FOLLOW-UP

Example:

User:

> "Open VS Code."

Nova:

> "VS Code is open."

User:

> "Open my hospital project."

Nova should understand that this is a continuation.

The user should not have to repeat unnecessary context.

---

# 80. VOICE CONFIRMATION

Voice confirmation should recognize phrases such as:

```text
yes
do it
continue
confirm
go ahead
cancel
no
stop
```

But do not interpret ambiguous speech as confirmation for destructive operations.

For high-risk operations, use explicit confirmation.

---

# 81. AGENT MEMORY VS CHAT HISTORY

Separate:

```text
conversation context
```

from:

```text
persistent memory
```

Do not dump the entire conversation into every model call indefinitely.

Create appropriate summaries.

---

# 82. UI STATES

Use polished animations for:

```text
IDLE
LISTENING
THINKING
PLANNING
EXECUTING
VERIFYING
WAITING
ERROR
COMPLETED
```

Example:

Listening:

* pulsing microphone ring

Thinking:

* subtle animated processing indicator

Executing:

* active task indicator

Completed:

* short confirmation animation

Do not over-animate.

---

# 83. NOTIFICATION SYSTEM

Nova should optionally show Windows notifications for:

* long task completed
* task failed
* confirmation required
* background task finished

Example:

> Nova completed your project startup.

---

# 84. BACKGROUND MODE

Nova should be able to run in the background with a tray icon.

Tray options:

```text
Open Nova
Pause listening
Resume listening
Stop current task
Settings
Exit
```

---

# 85. RESOURCE MANAGEMENT

Avoid excessive CPU/GPU usage.

The app should not continuously perform expensive vision inference.

Use event-driven screenshots.

Do not poll the entire screen continuously unless explicitly enabled.

---

# 86. PERFORMANCE TARGETS

Target:

* fast wake-word detection
* low-latency STT
* streaming model response when possible
* immediate UI feedback
* responsive desktop interface
* minimal unnecessary screenshots
* bounded tool execution

Measure:

```text
speech latency
model latency
tool latency
total task duration
```

---

# 87. PHASED DEVELOPMENT

Do not attempt to build everything blindly in one giant untested implementation.

Build in phases.

## PHASE 1 — CORE

Implement:

* Python backend
* NVIDIA provider
* basic agent
* tool registry
* open application
* terminal
* file system
* simple UI
* text input mode

First prove:

```text
User text
 ↓
Nemotron
 ↓
Tool call
 ↓
Windows action
 ↓
Result
```

## PHASE 2 — VOICE

Add:

* microphone
* STT
* TTS
* wake word
* interrupt

## PHASE 3 — BROWSER

Add Playwright.

## PHASE 4 — COMPUTER VISION

Add:

* screenshot
* multimodal model input
* screen analysis
* grounding
* mouse control
* visual verification

## PHASE 5 — MEMORY

Add:

* SQLite
* project aliases
* preferences
* task history

## PHASE 6 — SAFETY

Add:

* risk engine
* permission system
* confirmations
* emergency stop

## PHASE 7 — POLISH

Add:

* modern UI
* animations
* tray
* settings
* notifications
* diagnostics

## PHASE 8 — TESTING

Create full automated test and benchmark suite.

---

# 88. IMPLEMENTATION RULE

Do not stop after creating architecture documents.

Actually implement the application.

When you reach a major milestone:

1. create the files
2. implement code
3. install dependencies if appropriate
4. run the application/tests
5. identify errors
6. fix them
7. continue

Do not declare success merely because code was written.

---

# 89. WINDOWS-FIRST REQUIREMENT

The first target platform is:

**Windows 10/11**

Do not spend development effort on macOS or Linux initially.

Keep architecture portable where convenient, but prioritize reliable Windows control.

---

# 90. FIRST-RUN EXPERIENCE

On first launch, show setup wizard:

### Step 1

Welcome to Nova.

### Step 2

Configure NVIDIA API key.

### Step 3

Test NVIDIA connection.

### Step 4

Select microphone.

### Step 5

Test speech recognition.

### Step 6

Configure TTS.

### Step 7

Check screen-control permissions.

### Step 8

Run a safe test:

> "Open Notepad."

### Step 9

Complete setup.

---

# 91. HEALTH CHECK

Implement:

```text
System Health
```

Checks:

```text
NVIDIA API
Microphone
Speaker
STT
TTS
Browser
Screen capture
Mouse control
Keyboard control
Terminal
File system
Memory database
```

Show:

```text
✓ Ready
⚠ Optional issue
✗ Unavailable
```

---

# 92. DEBUGGING

If something fails, Nova should show meaningful messages.

Bad:

> Error.

Good:

> NVIDIA API connection failed. Check your API key or internet connection.

Bad:

> Could not open app.

Good:

> I could not find Visual Studio Code on this computer.

---

# 93. AGENT TOOL TIMEOUTS

Every external action needs a timeout.

Examples:

```text
terminal command timeout
browser navigation timeout
model timeout
mouse operation timeout
task timeout
```

Never allow accidental infinite waits.

---

# 94. TASK CANCELLATION

Every long-running task should carry a cancellation token or equivalent mechanism.

When user says:

> "Stop."

the executor should signal cancellation.

Avoid leaving orphaned processes.

---

# 95. PROCESS CLEANUP

When Nova launches temporary processes for:

* browser
* shell
* helper
* automation

manage lifecycle carefully.

Avoid zombie processes.

---

# 96. DOCUMENTATION

Generate:

```text
README.md
ARCHITECTURE.md
SECURITY.md
DEVELOPMENT.md
TOOLS.md
CONFIGURATION.md
TESTING.md
TROUBLESHOOTING.md
```

The README must include:

* what Nova is
* features
* architecture
* installation
* NVIDIA API setup
* environment variables
* running backend
* running frontend
* development mode
* security notes
* examples

---

# 97. INSTALLATION

Provide a reliable Windows setup process.

Ideally include:

```text
setup.ps1
```

and optionally:

```text
setup.bat
```

The setup should:

* check Python
* check Node.js
* create virtual environment
* install Python packages
* install frontend packages
* install Playwright
* verify dependencies
* create `.env`
* run health check

Do not install dangerous software automatically.

---

# 98. START COMMAND

Provide a simple developer workflow such as:

```text
setup.ps1
```

then:

```text
run.ps1
```

The exact scripts are up to you.

Goal:

**I should be able to start Nova with minimal manual effort.**

---

# 99. CODE DELIVERY STYLE

When generating code:

* provide complete files
* do not leave fake TODO implementations
* avoid pseudocode where actual implementation is expected
* ensure imports are correct
* ensure modules align
* keep configuration centralized
* keep code runnable

If a feature cannot yet be completed, explicitly isolate it behind an interface rather than pretending it works.

---

# 100. IMPORTANT: DO NOT BUILD A CHATBOT

Nova is not primarily a chatbot.

Its primary job is:

> **UNDERSTAND → PLAN → ACT → OBSERVE → VERIFY → REPORT**

Conversation is only the interface.

---

# 101. IMPORTANT: DON'T OVERUSE THE LLM

Do not call the model for simple deterministic operations if the application can safely perform them directly.

Example:

User:

"Open calculator."

Do not perform unnecessary vision reasoning.

Direct tool execution is preferred.

Use the LLM for:

* understanding
* planning
* choosing tools
* interpreting errors
* multimodal reasoning
* recovery
* ambiguous intent

---

# 102. IMPORTANT: DON'T BLINDLY TRUST MODEL OUTPUT

Validate all tool arguments.

Examples:

* path existence
* path safety
* command format
* browser URL
* coordinates
* timeout
* tool availability
* risk level

Reject malformed requests.

---

# 103. IMPORTANT: NO FABRICATION

If Nova did not actually perform an action, it must not claim that it did.

If a command failed:

Say it failed.

If the screen was unavailable:

Say vision was unavailable.

If a browser action did not complete:

Say it did not complete.

Accuracy is more important than sounding confident.

---

# 104. IMPORTANT: NO HIDDEN DATA COLLECTION

Nova is a personal computer agent.

Do not add:

* analytics
* telemetry
* remote logging
* tracking
* screenshot uploads
* silent background collection

unless explicitly requested.

---

# 105. FINAL USER EXPERIENCE

The ideal experience is:

User:

> "Hey Nova."

Nova:

> "Yes?"

User:

> "Open my hospital project, start the frontend, and show it in Chrome."

Nova:

> "Got it."

Then:

```text
Planning...
 ↓
Resolving project...
 ↓
Opening VS Code...
 ↓
Starting frontend...
 ↓
Verifying server...
 ↓
Opening Chrome...
 ↓
Checking application...
```

Finally:

> "Done. Your hospital project is running and open in Chrome."

This should feel like the computer itself is being operated by an intelligent assistant.

---

# 106. FUTURE EXTENSIBILITY

Design so future versions can add:

* WhatsApp automation
* email automation
* calendar
* GitHub
* Docker
* VS Code control
* Discord
* Spotify
* smart-home devices
* phone control
* scheduled tasks
* reminders
* autonomous coding
* background agents
* multiple agents
* remote control

But do NOT implement unrelated features before the core Windows agent is stable.

---

# 107. MVP DEFINITION OF DONE

The MVP is successful only when all of these work:

### Voice

```text
wake word
speech recognition
voice response
interrupt
```

### Computer

```text
open applications
close applications
keyboard
mouse
screenshots
```

### Terminal

```text
CMD
PowerShell
commands
output
errors
```

### Files

```text
create
read
move
copy
search
delete with confirmation
```

### Browser

```text
open
navigate
search
click
type
tabs
```

### Agent

```text
planning
tool calling
multi-step execution
verification
recovery
```

### Safety

```text
risk classification
confirmation
stop
cancellation
```

### UI

```text
modern dashboard
live status
task history
settings
memory
```

---

# 108. YOUR FIRST IMPLEMENTATION TASK

Do not immediately build every feature.

Start by implementing a working vertical slice:

```text
Microphone/Text
      ↓
STT if voice
      ↓
Nemotron
      ↓
Tool calling
      ↓
open_application
      ↓
run_terminal_command
      ↓
capture_result
      ↓
TTS response
```

The first milestone must support these voice commands:

```text
"Open CMD."

"Run ipconfig."

"Open Notepad."

"Type hello world."

"Open Chrome."

"Create a folder called Test on my desktop."
```

Then expand incrementally.

---

# 109. HOW YOU SHOULD WORK AS CLAUDE

You are not merely generating snippets.

Act as the engineering lead.

For every development stage:

1. Analyze the architecture.
2. Identify dependencies.
3. Create the required directories.
4. Implement the feature.
5. Connect it to existing modules.
6. Run tests.
7. Fix errors.
8. Validate the complete flow.
9. Document the implementation.
10. Continue to the next milestone.

Do not rebuild existing working modules unnecessarily.

Do not create duplicate implementations of the same feature.

Maintain a clear architecture throughout the project.

---

# 110. FINAL ENGINEERING PRINCIPLE

The entire system should follow:

```text
VOICE-FIRST
+
AGENTIC
+
MULTIMODAL
+
TOOL-DRIVEN
+
VERIFIED
+
SECURE
+
MODULAR
+
EXTENSIBLE
+
WINDOWS-FIRST
```

The final result should feel like:

> **A personal autonomous AI operating layer for Windows that I can control naturally using only my voice.**

Do not build a demo that only appears intelligent.

Build a real working application.

Do not fake capabilities.

Do not skip safety.

Do not hard-code the entire behavior.

Build the agent so that the AI decides which tools to use based on the user's goal, while the software enforces permissions and executes those tools reliably.

Start now with the architecture and first vertical slice, implement it completely, test it, fix problems, and then continue through the remaining phases until the complete Nova system is functional.
