# Step-by-step guide for each app

Written 24 December 2026. Buttons and limits change often, so names may differ slightly on your screen. None of these apps has been tested with these files yet. Not sure which to use? See [Which app to use](HOW-TO-USE.md#which-app-to-use).

| Go to | Use it when |
|---|---|
| [1. ChatGPT](#1-chatgpt) | Start here |
| [2. GitHub Copilot in VS Code](#2-github-copilot-in-vs-code) | ChatGPT is out of messages or can't run the script |
| [3. Claude](#3-claude) | You prefer Claude, or the first two don't work |
| [4. Microsoft Copilot app](#4-microsoft-copilot-app) | Nothing else is available |
| [5. Gemini, paid plan only](#5-gemini-paid-plan-only) | You already pay for Gemini |

## Before you open any app
Do this once: steps 1 to 3 of [Set up your computer](HOW-TO-USE.md#set-up-your-computer-once).

Do this before every round:
1. Double-click **`Refresh and build.bat`** and wait for **DONE** (about 3 minutes). Mac: `python3 scripts/build_packs.py`.
2. Check that it names the round you want.
3. In the game, open the **trade screen** and take a screenshot of the full team. It shows every price, the captain, the coach, credits and trades. Take two if it doesn't fit.

## 1. ChatGPT

**Set up once:** go to [chatgpt.com](https://chatgpt.com) or open the app, and sign in. A free account is enough.

**Each round:**
1. Click **New chat**. If you see **Chat** and **Work** at the top, stay on **Chat**. Don't use a temporary chat, a custom GPT or Deep research.
2. Leave the model as it is. On a paid plan, open the model list and choose the strongest reasoning model.
3. Click **+**, then **Add photos & files**. Add:
   - the zip in `packs/ChatGPT`, without unzipping it
   - your screenshots
4. Open `packs/ChatGPT/PROMPT.txt`, copy everything and paste it into the chat. Fill in trades left and cash if your screenshots don't show them.
5. Send it, and wait. It has to unzip the file and run the script.
6. Look for a trades table and a **Status** line. If they are missing, send:
   > Use Python to unzip the file and run recommend.py. Show me its output.
7. Continue with [After the answer](#after-the-answer-in-every-app).

**If it goes wrong:**
- *It can't run Python:* on a free plan, wait for your limit to reset, or use GitHub Copilot in VS Code. If **Work** is available, you can try the same steps there.
- *It shows an error:* send "Fix the problem and run it again. Don't guess the result."
- *You are out of messages:* wait a few hours or change app.
- *Don't upload the two text files in `packs/Copilot` on a free plan.* They are probably too long for it to read in full.

## 2. GitHub Copilot in VS Code

This is not the Microsoft Copilot app. It works directly in the folder on your computer, so there is nothing to upload except screenshots.

**Set up once:**
1. Install [VS Code](https://code.visualstudio.com/download) and open it.
2. Click **Sign In** at the top and sign in with a personal GitHub, Google or Apple account. Without a plan, you are signed up for Copilot Free.
3. Choose **File**, then **Open Folder**, and pick the folder that contains `AGENT.md`.
4. When asked, choose to **trust** the folder. Copilot can't run the script otherwise.

**Each round:**
1. Open the folder in VS Code.
2. Press **Ctrl+Alt+I** (Mac: Ctrl+Cmd+I) to open the chat, then **+** for a new chat.
3. Check the settings under the message box: **Agent** as the agent, **Auto** or **Copilot Fusion** as the model, and manual permissions.
4. Paste your screenshots into the message box.
5. Paste this, with the round filled in:
   > Follow AGENT.md. The data is already refreshed, so don't run fetch_data.py. Read my team, sell prices, cash and trades left from the screenshots and save them in state/teams/velotrome.json, with the new round number. Then run recommend.py for Round **[N]**. Check for newer news on my players and on anyone you suggest. Start your answer with the trades.
6. It asks before running commands. Read each request, and allow the ones that run the scripts in this folder.
7. Continue with [After the answer](#after-the-answer-in-every-app).

**If it goes wrong:**
- *It only talks and doesn't run anything:* check that **Agent** is selected and the folder is trusted.
- *"No module named ...":* run `py -m pip install -r requirements.txt` again.
- *You are out of credits:* they reset on the 1st of each month. Click the Copilot icon at the bottom of the window to see how much you have used.

## 3. Claude

**Set up once:** go to [claude.ai](https://claude.ai) or open the app, and sign in. A free account may be enough: it isn't confirmed that the free plan can run Python.

**Each round:**
1. Start a new chat. Don't use incognito (the ghost icon), because it isn't saved.
2. Leave the model as it is. On a paid plan, choose Opus.
3. Click **+**, then **Upload or add files**. Add the zip in `packs/ChatGPT` and your screenshots.
4. Click **+** again and turn on **Web search**, so it can look for late news.
5. Copy everything from `packs/ChatGPT/PROMPT.txt`, paste it and send it.
6. Look for a trades table and a **Status** line. If they are missing, send:
   > Use Python to unzip the file and run recommend.py. Show me its output.
7. Continue with [After the answer](#after-the-answer-in-every-app).

**If it goes wrong:**
- *It refuses the zip or can't run Python:* look in **Settings** for an option about running code or creating files, and turn it on. If there isn't one, use ChatGPT or GitHub Copilot in VS Code.
- *You reach the limit:* it tells you when it resets.

## 4. Microsoft Copilot app

It can't use the script here, so it works the trades out by hand. It can miss a better combination or get the cash wrong.

**Set up once:** open **Copilot** from the Windows taskbar or go to [copilot.microsoft.com](https://copilot.microsoft.com), and sign in with a personal Microsoft account.

**Each round:**
1. Start a new chat. If you can choose a mode, pick the one that thinks longest (for example **Think deeper**).
2. Click **+** or the attach button. Add these from `packs/Copilot`, plus your screenshots:
   - `1-rules.txt`
   - `2-data-R[N].txt`, where [N] is the round
3. If it doesn't accept that many files, send the two text files first and the screenshots in the next message.
4. Copy everything from `packs/Copilot/PROMPT.txt`, paste it and send it.
5. Check that it read the whole file:
   > What are the last three lines of the data file? How many guards, forwards and centers does it list?

   Compare with the file. If it is wrong, it didn't read everything, so don't trust the trades.
6. Add up the prices yourself: money from sales plus cash must cover the purchases.
7. Continue with [After the answer](#after-the-answer-in-every-app). The answer always stays **Provisional**.

## 5. Gemini, paid plan only

Skip the free version: it can only read about 32,000 tokens (pieces of words) at once, and the two text files are probably longer than that. No Gemini plan can take the zip, because it has more than 10 files.

**Set up once:** go to [gemini.google.com](https://gemini.google.com) and sign in with the Google account that has the paid plan.

**Each round:**
1. Start a new chat and choose the strongest model offered.
2. Click **Add files**, then **Upload files**. Add `1-rules.txt` and `2-data-R[N].txt` from `packs/Copilot`, and your screenshots.
3. Copy everything from `packs/Copilot/PROMPT.txt`, paste it and send it.
4. Do the same checks as steps 5 and 6 for the [Microsoft Copilot app](#4-microsoft-copilot-app).
5. Continue with [After the answer](#after-the-answer-in-every-app). The answer always stays **Provisional**.

## After the answer, in every app
Stay in the same chat for the whole round.

1. **Check that it read your team correctly.** With `PROMPT.txt`, the answer ends with this list. Correct any mistake and ask it to run again. If the list is missing, send:
   > List the 10 players, the coach, captain, cash and trades left you read from my screenshots.
2. **Confirm the prices.** Send screenshots of the live price of each suggested player and coach.
   > Here are the live prices. Run everything again with them.
3. **Make the trades in the game yourself.** Then send a screenshot of the finished team.
   > This is my final team. Does it match your recommendation?
4. **Just before the lock:**
   > Last check: any news on my starters, 6th player or captain?
5. **Between turns,** at least an hour before the next lock if you can. Send a screenshot with the points so far.
   > Turn 1 is finished, here is my team with scores. Follow the between-turns rules: should I change my lineup or captain?
6. **Second team, VeloTrome Subs:** finish VeloTrome first, because both teams shouldn't end up with the same players. Then send screenshots of the second team.
   - **ChatGPT and Claude:** stay in the same chat and paste `packs/ChatGPT/PROMPT-SECOND-TEAM.txt`. No need to upload the zip again.
   - **GitHub Copilot in VS Code:** paste the same text, but replace `python3` with `py`.
   - **Microsoft Copilot app and Gemini:** send this:
     > Do the same for my second team, VeloTrome Subs, in the new screenshots. It has its own cash and trades. Try to share no more than 4 players with my first team.
7. **Save the "Save for next time" block** at the end of the answer. Paste it into your next chat.

For the next round, run `Refresh and build.bat` again and start a **new chat** with the new files.
