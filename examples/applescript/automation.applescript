tell application "Bloodtty"
  activate
  new window
  delay 0.5
  new tab
  delay 0.3
  send text "echo 'AppleScript works'" & return
  delay 0.2
  set title "Bloodtty Automation Demo"
  get title
end tell
