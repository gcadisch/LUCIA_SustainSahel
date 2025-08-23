set MY_PYTHON_GREATER_OR_EQUAL_2_6_PATH="C:\python26\python.exe"
set MY_PATH_TO_INNO_SETUP="C:\Program Files\Inno Setup 5\Compil32.exe"

%MY_PYTHON_GREATER_OR_EQUAL_2_6_PATH% Lucia_Master_Unicode_ValidationPickle.py

timeout /t 5

%MY_PYTHON_GREATER_OR_EQUAL_2_6_PATH% setup.py

timeout /t 5

start %MY_PATH_TO_INNO_SETUP% .\setupFolder\luciaInnoSetupScript.iss
timeout /t 5