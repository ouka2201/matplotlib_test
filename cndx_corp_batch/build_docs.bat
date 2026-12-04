@echo off
chcp 65001 > nul
setlocal

:: バッチの場所からパスを自動計算
set "PROJECT_ROOT=%~dp0"
set "DOCS_DIR=%PROJECT_ROOT%docs"

:: 仮想環境の sphinx-build のフルパスを環境変数を設定
set "SPHINXBUILD=%PROJECT_ROOT%.venv\Scripts\sphinx-build.exe"

echo [1/2] 古いキャッシュをクリア中...
if exist "%DOCS_DIR%\source\generated" rmdir /s /q "%DOCS_DIR%\source\generated"
if exist "%DOCS_DIR%\build" rmdir /s /q "%DOCS_DIR%\build"

echo [2/2] ドキュメントをビルド中...
cd /d "%DOCS_DIR%"

:: make.bat を実行
call make.bat html

if %errorlevel% equ 0 (
    echo ビルド成功: %DOCS_DIR%\build\html\index.html
) else (
    echo ビルド失敗
)

pause