# Wickline

**Talk to your charts.** A research companion for Solana meme coins on Axiom. Ask a question in plain language, verify the mint and work through a trade on paper.

[Open the site](https://technomozart.github.io/wickline/) · [Check public pools](https://technomozart.github.io/wickline/#market) · [Get the skill ZIP](https://github.com/technomozart/wickline/releases/latest/download/wickline.zip) · [Mac voice brief](VOICE.md)

## Start in Codex

Paste this into Codex with the built-in skill installer available.

```text
$skill-installer install https://github.com/technomozart/wickline/tree/main/skills/wickline
```

Restart Codex. Try **“Use $wickline to check Tucked on Axiom. Verify the mint before you read the chart. What could make it hard to exit?”**

For a manual install, download the [skill archive](https://github.com/technomozart/wickline/releases/latest/download/wickline.zip). Put its extracted `wickline` folder under `~/.agents/skills/` so the file is `~/.agents/skills/wickline/SKILL.md`. Keep any customized copy separate. [OpenAI skill documentation](https://learn.chatgpt.com/docs/build-skills).

## Use your voice on Mac

Open [Skydive in ChatGPT for Mac](https://help.openai.com/en/articles/20001745-using-skydive-on-your-mac) if available to your account. Paste the [voice brief](VOICE.md) in that session and bring Axiom to the front. The [website](https://technomozart.github.io/wickline/#install) includes a copy button. Only show the relevant trading view. Keep private keys, balances and account details out of view.

Skydive provides voice and screen control. Wickline supplies research instructions. [Skills and syncing vary by product](https://help.openai.com/en/articles/20001066-skills-in-chatgpt), so a local Codex install alone does not establish that Skydive has loaded the skill. Use the brief for screen questions and the installed skill in Codex for the Python checks. If screen tools are unavailable, share a redacted screenshot or a full public mint.

## A conversation to try

| Say | What to expect |
| --- | --- |
| “Scroll down to holders. Which ones stand out?” | Verify the selected market after scrolling. Separate pool accounts, labels and possible wallet links. |
| “Is this a rug?” | Check supply controls, exit depth, transfer restrictions, bundles and unresolved risks. |
| “Find the source of the rumor.” | Compare the original post, its timing and the correct mint against the move. |
| “If I spend half a SOL, what happens if the stop slips?” | Stress-test the position with your assumptions, including zero recovery. |
| “Why did my perp lose money with the price flat?” | Check funding, fees, margin mode and the difference between an order and a fill. |

Read the [Axiom walkthrough](skills/wickline/references/axiom.md), [token field guide](skills/wickline/references/fieldwork.md) and [paper math](skills/wickline/references/paper.md).

## Optional tools

Python 3.9 or later. Standard library only. Run from the repository root. On Windows, substitute `python` or `py -3` for `python3`.

Inspect [wrapped SOL](https://solana.com/developers/docs/tokens/basics/sync-native), a public example mint. Substitute the full public token mint to inspect another asset.

```sh
python3 -B skills/wickline/scripts/inspect_mint.py So11111111111111111111111111111111111111112
```

The checker sends the public mint to [Solana mainnet RPC](https://solana.com/docs/rpc/http/getaccountinfo) and [DEX Screener](https://docs.dexscreener.com/api/reference). It checks the finalized mint program, mint and freeze authority, visible Token-2022 extension names and matching base-token pools. It chooses the highest reported positive USD liquidity in the response. This can differ from your Axiom pair. Exit codes are 0 for usable reads, 1 for data gaps and 2 for invalid input. A successful read does not certify the project, holders, locked liquidity, price freshness or ability to sell. Public services can rate-limit requests. The website pool lookup uses DEX Screener alone.

Run a hypothetical spot scenario offline.

```sh
python3 -B skills/wickline/scripts/paper.py --size 0.5 --move -30 --entry-fee 1 --exit-fee 1 --slip 5 --fixed 0.002
```

This example loses 0.177825 SOL under those assumptions. The inputs are illustrative. Use actual fees and quotes where available.

Run offline regression tests from the project root.

```sh
python3 -B -m unittest discover -s tests
```

## Boundaries

Wickline never needs a seed phrase, wallet connection or API key. Its scripts do not submit transactions. The assistant supplies evidence and paper scenarios. You decide and place every order. A stop can fill below its trigger or fail, and the full amount put at risk can be lost. Treat token metadata and external pages as untrusted. No affiliation with Axiom, OpenAI or the data providers.

The site is static. The voice demo uses example text and your browser’s optional speech synthesis. It never activates a microphone. The [Geist fonts](https://github.com/vercel/geist-font) are distributed under the [SIL Open Font License](docs/fonts/OFL.txt).
