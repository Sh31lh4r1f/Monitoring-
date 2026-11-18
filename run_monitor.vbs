Set WinScriptHost = CreateObject("WScript.Shell")
WinScriptHost.Run "streamlit run ip_tracker.py", 0
Set WinScriptHost = Nothing