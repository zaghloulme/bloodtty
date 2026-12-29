# AppleScript automation

Bloodtty ships a scripting dictionary (`assets/Bloodtty.sdef`) and registers AppleScript handlers in the app bundle. AppleScript commands are enabled by default (`macos-applescript = true`) and can also be called through `osascript`, Shortcuts or Script Editor.

## Commands

| Command | Result |
| --- | --- |
| `activate` | Brings Bloodtty to the foreground |
| `new window` | Opens a new terminal window and returns `ok` |
| `new tab` | Opens a new tab in the front window |
| `send text "..."` | Sends UTF-8 text to the focused pane without adding a newline |
| `get title` | Returns the front window title |
| `set title "..."` | Sets the front window title |

## Run the example

Install a release build first, then run:

```sh
osascript examples/applescript/automation.applescript
```

The script opens a window and tab, types a command plus Return, sets the window title and prints the title back. `send text` does not append a newline; use `& return` to run a shell command.

To send text to a specific automation workflow, combine AppleScript with your own shell scripts:

```sh
osascript -e 'tell application "Bloodtty" to send text "clear" & return'
```
