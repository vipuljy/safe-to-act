@echo off
cd /d "%~dp0"
py -m pip install -r requirements.txt
py safe_to_act.py examples\shop_guess.json
py safe_to_act.py examples\shop_ask.json
pause
