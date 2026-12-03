# Claude Wrapped 🎁

Your year with Claude as swipeable story cards, ready for Instagram. Claude builds it for you in a chat, in about 5 minutes. Nothing to install, works on Windows and Mac.

![Six example story cards: summary, highlight, replies, turbo month, tokens, night owl](examples/preview.png)

*Example with demo data. Each card is saved as a 1080 × 1920 story image, see the [examples](examples) folder.*

## 1. Get your chat history

On [claude.ai](https://claude.ai) (in your browser or the Claude desktop app, not the phone app):

**Settings → Privacy → Export data**

You'll get an email with a download link. Download the `.zip` file. The link only works for 24 hours.

## 2. Download the Wrapped file

Click **`claude-wrapped.py`** in the file list above, then the download button (↓) on the right.

## 3. Let Claude build it

Open a **new chat** on claude.ai, attach both files (your export `.zip` and `claude-wrapped.py`) and paste this:

```
Make my Claude Wrapped. I attached my Claude data export and claude-wrapped.py.
1. Ask me my first name and what I'm proud of this year (up to two numbers and one highlight, e.g. "3 side projects shipped").
2. Put my answers in wrapped_config.json, in the format described at the top of claude-wrapped.py.
3. Run: python3 claude-wrapped.py <my export file> --year 2026
4. Show me my-claude-wrapped.html as an artifact so I can swipe through it.
```

## 4. Post it

Swipe through your Wrapped, then tap **Save story images**. You get one image per card, already in story size (1080 × 1920) with space left for Instagram's buttons.

- **Phone:** press and hold an image → *Save to Photos*
- **Computer:** right-click an image → *Save image as*

Post them as a story and tag **#ClaudeWrapped**.

---

### Good to know

- **Claude says it can't run the file?** Turn on *Code execution and file creation* (called *Create and edit files* in newer versions) in Settings → Capabilities.
- **The export is too big to attach?** Unzip it and attach only `conversations.json`.
- **Is my data safe?** Your export only goes into your own Claude chat, like any other file you attach.
- **The token number is an estimate.** It's based on the text in your chats. Anthropic doesn't publish how many tokens a plan includes.
