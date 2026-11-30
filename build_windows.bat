@echo off
rem Gera o executavel do Dicey Dungeon Adventure (rode no Windows, dentro desta pasta).
rem Precisa do Python instalado (python.org, marcando "Add python.exe to PATH").
py -m pip install -r requirements.txt
py -m PyInstaller --onefile --noconsole --name DiceyDungeonAdventure main.py
rem As imagens e os sons NAO ficam dentro do .exe: copia a pasta assets para ao lado dele.
xcopy /E /I /Y assets dist\assets
echo.
echo Pronto! Para entregar, compacte (zip) o CONTEUDO da pasta "dist":
echo   dist\DiceyDungeonAdventure.exe  e  dist\assets
echo Teste antes: abra o .exe pelo CMD para ver mensagens de erro, se houver.
pause
