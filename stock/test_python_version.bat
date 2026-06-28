@echo off
echo Testing Python version...
py -3.13 --version
echo Exit code: %errorlevel%
py --version
echo Exit code: %errorlevel%
where python
echo Exit code: %errorlevel%
where py
echo Exit code: %errorlevel%
pause