# Windows setup, step by step

Allow about an hour, mostly downloads. Do one step at a time and compare your screen with "You should see". You need Windows 10 or 11 and about 3 GB of free space.

## Words used here

| Word | Meaning |
|---|---|
| Terminal | A window where you type commands |
| PowerShell | The Windows language those commands use |
| Package | Code written by others that Python can use |
| Virtual environment | A private set of packages for one project |
| Repository | A project folder whose history is tracked by Git |
| Commit | A saved snapshot of the project |

## Step 1. Install Python 3.14

1. Open the Start menu, type `PowerShell`, and open **Windows PowerShell**.
2. Paste this and press Enter. It installs the official Python install manager from the Microsoft Store. If Windows asks you to accept terms, type `Y`.

   ```powershell
   winget install 9NQ7512CXL7T
   ```

3. Close PowerShell and open it again, so that it notices the new program.
4. Install Python 3.14, then check it:

   ```powershell
   py install 3.14
   py -V:3.14 --version
   ```

**You should see** `Python 3.14.` followed by another number.

If the install manager asks setup questions, accept its suggestions.

**If `py` is not recognized:** open Start, type `Manage app execution aliases`, and turn on the Python entries. If you had an older Python, also uninstall "Python Launcher" under Settings > Apps > Installed apps.

## Step 2. Install Git

```powershell
winget install --id Git.Git -e --source winget
```

Close and reopen PowerShell, then run:

```powershell
git --version
```

**You should see** `git version` and a number.

## Step 3. Install Visual Studio Code

This is the editor where you will read and write code.

```powershell
winget install --id Microsoft.VisualStudioCode -e --source winget
```

Open VS Code. Click the Extensions icon on the left (four squares), search for `Python`, and install the one published by Microsoft.

## Step 4. Put the project in place

1. In PowerShell, make a folder. `$HOME` means your personal folder, such as `C:\Users\YourName`.

   ```powershell
   mkdir $HOME\projects
   ```

2. In File Explorer, right-click the downloaded `ai-motor-fault-detection.zip` and choose **Extract All**.
3. Extract to `C:\Users\YourName\projects`, using your own user name.
4. In VS Code, choose **File > Open Folder** and select `ai-motor-fault-detection`. If asked, choose **Yes, I trust the authors**.

**You should see** `README.md` and folders such as `docs` and `src` on the left. If you see only another `ai-motor-fault-detection` folder, open that inner one.

Avoid Desktop and Documents if OneDrive syncs them. It would try to upload thousands of package files.

## Step 5. Create the virtual environment

In VS Code, choose **Terminal > New Terminal**. Use this terminal from now on.

```powershell
py -V:3.14 -m venv .venv
```

This creates a folder called `.venv` with its own copy of Python. Packages installed there cannot disturb other projects. It takes up to a minute and prints nothing.

Now switch it on:

```powershell
.\.venv\Scripts\Activate.ps1
```

**You should see** `(.venv)` at the start of the line. Repeat this command whenever you open a new terminal and `(.venv)` is missing.

**If you see "running scripts is disabled on this system":** run the next line, answer `Y`, then activate again. It lets your own account run local scripts, while downloaded scripts still need a signature.

```powershell
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
```

## Step 6. Install the packages

```powershell
python -m pip install -r requirements-dev.txt
```

`pip` is Python's package installer. `-r` tells it to read the list from a file. This takes a few minutes.

**You should see** a line starting with `Successfully installed`. A notice about a new pip version is harmless.

## Step 7. Check everything

```powershell
python scripts/check_environment.py
pytest
```

The first command checks your computer. The second runs the project's tests, which compare the bearing calculations with CWRU's published values.

**You should see** `Ready.` from the first command and `72 passed, 8 skipped` from the second. The skipped tests need the data from Step 8.

**If you see "An Application Control policy has blocked this file":** Windows did not recognize a newly installed file. Wait a minute and run the same command again. This cleared the block when it happened on this project. It can appear again the first time another package is used, such as scikit-learn in Stage 4. Leave Windows protection switched on.

## Step 8. Download the data and build the database

```powershell
python scripts/build_dataset.py
pytest
```

The first command downloads 40 recordings from CWRU and builds the database. How long it takes depends on your internet connection. If it stops, run it again and it continues with the files that are missing.

**You should see** a small table with 101 normal windows, then `78 passed, 2 skipped` from `pytest`.

Now calculate the features and draw the charts:

```powershell
python scripts/build_features.py
python scripts/plot_spectra.py
```

**You should see** `Saved 1146 rows of features.` and two pictures in `reports/figures`.

Then train and test the models:

```powershell
python scripts/train_model.py
python scripts/plot_results.py
```

**You should see** a table of scores ending with `A7 missed`. That is the expected result, not an error. [Stage 4 explained](10-stage-4-explained.md) says why. Scores on Windows may differ very slightly.
Whenever you run `build_dataset.py` again, run `build_features.py` again too, because the database is rebuilt from scratch.

Finally, run the test on new bearings. It downloads 36 more recordings:

```powershell
python scripts/evaluate_fan_end.py
python scripts/plot_fan_end.py
```

**You should see** `Target passed`. Read [Stage 4b explained](12-stage-4b-explained.md) before quoting the score, because the model also raises many false alarms.

Train the models for the dashboard, then open it:

```powershell
python scripts/train_pair.py
pytest
streamlit run app/dashboard.py
```

**You should see** `80 passed`, and then the dashboard in your browser. If the terminal asks for an email address, leave it empty and press Enter. Press Ctrl+C in the terminal to stop the dashboard.

## Step 9. Start tracking with Git

Tell Git who you are. This appears in every commit and becomes public if you publish, so use GitHub's private address. Find it at <https://github.com/settings/emails>. It ends in `@users.noreply.github.com`.

```powershell
git config --global user.name "Pavani Chamakura"
git config --global user.email "YOUR-PRIVATE-ADDRESS@users.noreply.github.com"
```

Make the project a repository and look at what will be saved:

```powershell
git init -b main
git add .
git status
```

- `git init -b main` starts tracking this folder, with a main line of history called `main`.
- `git add .` selects all files for the next snapshot, except those listed in `.gitignore`.
- `git status` shows what is selected.

**Check:** `.venv` and `.mat` files must not be in the list.

Save the snapshot:

```powershell
git commit -m "Add project design and data preparation"
git log --oneline
```

**You should see** one line with a short code and your message. All of this stays on your computer. Nothing goes to GitHub until you connect a remote repository and run `git push`.

## Each time you come back

1. Open the folder in VS Code and open a terminal.
2. Run `.\.venv\Scripts\Activate.ps1` if `(.venv)` is missing.
3. Work in small steps and run `pytest`.
4. Save with `git add .` and `git commit -m "What changed"`.
