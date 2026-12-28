# How to use this to run your EuroLeague Fantasy team

**Only want the steps for ChatGPT? Open [START-HERE.txt](START-HERE.txt). Special rounds and the retest after Round 23: [CHECKLIST.txt](CHECKLIST.txt).**

You send screenshots and a short prompt. The agent refreshes the data, checks injuries, searches every player and coach, and tells you what to change. You make the moves in the game yourself.

## Set up your computer (once)
1. **Unzip** the folder anywhere, for example in Documents.
2. **Install Python** (free) from [python.org](https://www.python.org/downloads/), 3.11 or newer. To check it on Windows, type `py --version` in a terminal.
3. **Install the packages.** Open a terminal in the folder (Windows: open the folder, click the address bar, type `cmd`, press Enter) and run:

   | Windows | Mac or Linux |
   |---|---|
   | `py -m pip install -r requirements.txt` | `python3 -m pip install -r requirements.txt` |

   If a Mac says the environment is "externally managed", run `python3 -m venv .venv`, then `source .venv/bin/activate`, and try again.
4. **Check it works:** `py -m pytest scripts/tests -q` (Mac: `python3 -m pytest scripts/tests -q`). It should end with "52 passed".
5. **Choose where to chat.** Recommended: **ChatGPT**, the free version is fine. See [Which app to use](#which-app-to-use), then follow the steps for it in the [app guide](APP-GUIDE.md).

## Start a chat
The **[app guide](APP-GUIDE.md)** has the exact steps for ChatGPT, GitHub Copilot in VS Code, Claude, the Microsoft Copilot app and Gemini.

The prompts below that start with "Follow AGENT.md" are for assistants that work directly in this folder, such as GitHub Copilot in VS Code. In a chat app, use its `PROMPT.txt` for the first message.

## What to screenshot

| When | Show |
|---|---|
| Before the round | The **trade screen** with your full team: starters, 6th, bench, coach, captain, every price, credits and trades. `0/4` trades means none used |
| After it suggests trades | The live card or price of **each incoming player and coach** |
| Between turns | Your team with the points so far |

If names are cut off or two players share a surname, add the full name and club in your message.

## Each round

### Step 1: before the round (the day before, or that morning)
> Follow AGENT.md. Refresh all data, then tell me which trades to make for Round **[N]**. My team is in the screenshot. Start with the trades.

If the screenshot doesn't show them, add your trades left and cash. The answer opens with the trades, each with its scorecard and hot or cold streak check, then the captain, lineup and risks. It will be marked **Provisional** until live prices are confirmed.

### Step 2: confirm the prices
> Here are the live prices. Re-run and certify the trades.

Prices can change the answer, so wait for this before trading.

### Step 3: make the moves in the game
Then send a screenshot of the finished team:
> This is my final team. Save it and check it matches your recommendation.

### Step 4: just before the lock
> Follow AGENT.md. Last check before the lock: any news on my starters, 6th player or captain?

### Step 5: between turns
Send it at least an hour before the next lock if you can.
> Follow AGENT.md, between turns. Round **[N]**, turn 1 is finished. Should I change my lineup or captain?

### Step 6: after the round (optional)
> Follow AGENT.md. Review our Round **[N]** decisions and fill in the outcome in the decision log.

## Other prompts
Start each with *"Follow AGENT.md."*

| You want | Say |
|---|---|
| Compare two players | Jones or Francisco for Round [N]? |
| Keep or sell | Should I sell [player]? Who is the best replacement I can afford? |
| Avoid a streak trap | Is [player] a real improvement or just a hot run? |
| Find a bargain | Which good players are in a cold dip with their role intact? |
| Use the last trade or not | Is a fourth trade worth it, or should I stop at three? |
| Change the coach | Is a coach change worth a trade this round? |
| A safer or bolder team | Show me the safest version and the highest-upside version. |
| Your second team | Paste `packs/ChatGPT/PROMPT-SECOND-TEAM.txt` with its screenshots, after finishing the first team |
| A new team from scratch | Build me the best team for [budget] credits. |

## Reading the answer

| Term | Meaning |
|---|---|
| **Certified** | Every check passed, including live prices |
| **Provisional** | Good advice, but something is unconfirmed. It says what |
| **FAIL** | Don't use it. The agent should fix it first |
| **Floor / central / ceiling** | A bad, typical and good night for that player |
| **Purpose** | Main upgrade (2+ points for your team), Pays for another trade, or Minor and optional |
| **Projection** | The main prediction. It picks the trades |
| **Second opinion** | A cross-check using price, form, opponent and likely minutes. *Agrees*: more confidence. ***Disagrees***: check the news before making that trade |
| **Scorecard** | Five green or red lights: minutes, teammate out, opponent defense, home, team strength. Each light is named, for example "2 green: home, stronger team; 1 red: minutes falling"; lights not mentioned are neutral. Mostly green means a good week. It guides close calls and doesn't pick trades |
| **News** | Clear news changes the decision: a player ruled out can't be bought and is sold if you own him; a doubtful one can't be bought or captain. Other news is shown for you to read |
| **Form Watch** | Players far above or below their usual level lately. Most of it fades by the next game |
| **Lean** | A small edge. Your own view can reasonably decide it |

## Good to know
- **Special rounds:** the answer has a section "Checks for this round" when something is different: unlimited trades, a moved game, a short break, the last round or a retest. [CHECKLIST.txt](CHECKLIST.txt) says what to do.
- **Unlimited trades:** Round 23 is the next known unlimited round. Other rounds allow 4, and a coach change uses one.
- **Prices** come from BasketStories, the only site found that lists this game's prices. The game itself needs your login. BasketStories sometimes blanks its prices for a while after a round; the script then estimates them and says so. Always check the price in the game before buying.
- **Newcomers:** a player with fewer than 5 games is also judged by his price, so one big night doesn't make him look like a star.
- **Not playing:** anyone who missed his club's last two rounds isn't suggested, unless there is news that he is back.
- **Two teams:** each has its own cash and trades. Finish your main team first. For the second team the script shares as few players as it can for at most 2 points, and says if both start with the same captain.
- **Rounds 1–5** use their own rules automatically, because players have little history. **Round 1 isn't automated yet.**
- **RotoWire** may block the scripts. If you see news there or on social media, paste it in.
- It can't make trades or see your account, and it can be wrong. It aims for good decisions, not guaranteed points.

## Prepare the files for a chat app
You don't need Python on the computer where you chat. You do need it on the computer that refreshes the data: do steps 1 to 3 of the setup there once.

**Before each round, on the computer with Python:** double-click **`Refresh and build.bat`** (Mac: `python3 scripts/build_packs.py`). Do it after the previous round's last game, and as close to the new round as you can. It takes a few minutes and makes a `packs` folder. For a specific round: `py scripts/build_packs.py 23`. If Windows shows a blue "Windows protected your PC" box, choose **More info**, then **Run anyway**.

Then follow the [app guide](APP-GUIDE.md).

- **Check that it really ran the scripts.** The answer should have a Status line: CERTIFIED, PROVISIONAL or FAIL. If not, treat it as general advice.
- **Chats forget.** Copy the "Save for next time" block at the end and paste it into your next chat.
- Keep the files private, because BasketStories limits its data to personal use.

## Which app to use

> **This research is as of 24 December 2026.** Prices, limits and features change often. Check them on the app's own site before you pay.

**Best free: ChatGPT. Best paid: ChatGPT Plus ($20 a month).** Start free. The scripts pick the trades, so a paid plan mainly gives you more messages and more careful reading of screenshots and news.

### Free versions

| Rank | App | Why |
|---|---|---|
| 1 | **ChatGPT Free** | Takes the zip. Reviewers found it better than Claude and Gemini at reading complex images, which helps with screenshots. Limit: about 10 messages every 5 hours (March 2026 figure); a round needs about 4 to 6 |
| 2 | **GitHub Copilot Free**, in VS Code | Runs the scripts on your own computer, with nothing to upload. The monthly allowance is limited, and GitHub doesn't say how much it is |
| 3 | **Claude Free** | Strong model. Not confirmed that the free plan runs Python |
| 4 | **Microsoft Copilot app** | Works the trades out by hand from the text files, so it is less exact |
| Skip | **Gemini Free** | Doesn't take the zip (10 files at most), and the text files are probably too long for it to read in full |

### Paid versions

| Plan | Price a month | Verdict |
|---|---|---|
| **ChatGPT Plus** | $20 | Best overall: stronger reasoning models, and about 160 messages every 3 hours (March 2026 figure) |
| **GitHub Copilot Pro** | $10 | Best value if you are happy in VS Code: you choose the model, and it runs the scripts on your computer |
| **ChatGPT Go** | $8 | Only if you keep running out of messages. Limited reasoning, and may show ads |
| **Claude Pro** | $20 | Excellent, but no clear advantage for this job |
| **Google AI Pro** | About $20 | Can read the text files, but still can't take the zip |

**When to pay:** only if free ChatGPT runs out of messages, misreads your screenshots or won't run the script. Then try one month of Plus.

### How sure this is
- None of these apps has been tested with these files yet.
- The ChatGPT, Claude and Gemini product sites couldn't be opened during the research. Their prices and message limits come from reviews.
- **Official pages used:** [GitHub Copilot plans](https://docs.github.com/en/copilot/get-started/plans), [Gemini limits](https://support.google.com/gemini/answer/16275805?hl=en), [Gemini file uploads](https://support.google.com/gemini/answer/14903178?hl=en).
- **Reviews used:** Zapier on [Claude and ChatGPT](https://zapier.com/blog/claude-vs-chatgpt/) (December 2026), [ChatGPT Go](https://zapier.com/blog/chatgpt-go/) (March 2026) and [Gemini and ChatGPT](https://zapier.com/blog/gemini-vs-chatgpt/) (April 2026); PCMag on [ChatGPT and Claude](https://www.pcmag.com/comparisons/chatgpt-vs-claude-after-testing-both-ai-chatbots-i-have-a-clear-favorite) and [ChatGPT and Gemini](https://www.pcmag.com/comparisons/chatgpt-vs-gemini-dont-pick-a-chatbot-until-you-read-this) (August 2026).

## If something goes wrong

| Problem | Say or do |
|---|---|
| It answers without using the files | "Read AGENT.md first and follow the workflow." |
| It skips the scripts | "Run recommend.py and show me its output." |
| Wrong player | Give the full name and club, and ask it to redo the analysis |
| "No module named ..." | Run the package install from the setup section again |
| A website fails or looks out of date | "Which sources failed, and does it change the answer?" |
| Your cash doesn't match | Send a screenshot. The game is always right |
| Short of time | "I have 15 minutes. Captain and lineup only." |

## More detail
[App guide](APP-GUIDE.md): steps for each app · [AGENT.md](AGENT.md): the agent's rules · [SUMMARY](SUMMARY.md): what we agreed · [README](README.md): status and open items · [CHANGELOG](CHANGELOG.md): what changed from your original prompt · [Decision log](state/decision-log.md): past advice
