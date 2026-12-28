# Jinn on Windows 11

Everything is installed for you alone, without administrator rights, into `%LOCALAPPDATA%\Jinn`. Nothing else on the computer is changed.

## What you need

- Windows 11 or 10, 64-bit
- 16 GB of memory for the normal brain, or 8 GB with the lighter one (Qwen 3.5 2B)
- 12 GB of free disk space and an internet connection for the first hour
- A microphone. For hands and face, a camera

## Install

1. On the project's page press **Code**, then **Download ZIP**. (The project is private: sign in to GitHub first.)
2. Right-click the file, **Extract All**.
3. Double-click **Install on Windows.bat**. If Windows says "Windows protected your PC", press **More info**, then **Run anyway**: the file is not signed.
4. It asks whether to install **Ollama**. Say yes, it runs the brain on your computer.
5. At the end it tries every part and writes `ok` or `MISS` beside it.

## The first start

1. Start **Jinn** from the desktop. Windows does not ask about the microphone; when it blocks it, Jinn says so and opens the right page of the settings.
2. **Settings, Models and set-up, Get all of them.** About 8 GB. You can go on working, and a stopped download continues where it was.
3. For quick answers: **Settings, Your AI**, and add a free NVIDIA or Gemini key. The steps are written there.
4. Say "teach me the hand signs" or "what can you do".

## When something is wrong

Open PowerShell and run this. It shows what is missing:

```powershell
$env:PYTHONPATH="$env:LOCALAPPDATA\Jinn\app\src"; & "$env:LOCALAPPDATA\Jinn\venvs\jinn\Scripts\python.exe" -m jinn.doctor
```

| What you see | What helps |
|---|---|
| Nothing opens | Look into `%LOCALAPPDATA%\Jinn\server.log`; the last lines say why |
| "Port 8786 in use" | Jinn runs already, or another program uses this port. Restart the computer |
| It does not hear | Windows Settings, Privacy, Microphone: allow desktop apps |
| No camera | Same place, Camera. Close other programs that use it. The reason is in `%LOCALAPPDATA%\Jinn\hands.log` |
| The picture flickers | Settings, This laptop, “If the picture flickers”: take OpenGL, and if that does not help the calm way |
| It cannot press buttons in one program | That program runs as administrator. Windows does not let normal programs touch it |
| Slow answers | Without an online key everything runs on your processor. Take the lighter brain, or add a key |

**Update:** download the new ZIP and run the same file again. What Jinn learned stays.

**Remove:** delete the folder `%LOCALAPPDATA%\Jinn`, the folder `%APPDATA%\Jinn` (your keys) and the two shortcuts.

---

## বাংলায়

সবকিছু শুধু আপনার নিজের অ্যাকাউন্টে বসে, অ্যাডমিন লাগে না। ফোল্ডার: `%LOCALAPPDATA%\Jinn`

**ইনস্টল**
1. প্রজেক্টের পাতায় **Code**, তারপর **Download ZIP**। (প্রজেক্টটা private, তাই আগে GitHub-এ সাইন ইন করুন।)
2. ফাইলে ডান ক্লিক, **Extract All**।
3. **Install on Windows.bat**-এ ডাবল ক্লিক। "Windows protected your PC" এলে **More info**, তারপর **Run anyway**।
4. **Ollama** ইনস্টল করবে কি না জিজ্ঞেস করলে Y দিন। ওটা দিয়েই ব্রেইন আপনার কম্পিউটারে চলে।
5. শেষে প্রতিটা অংশ পরীক্ষা করে পাশে `ok` বা `MISS` লেখে।

**প্রথমবার চালানো**
1. ডেস্কটপ থেকে **Jinn** চালু করুন, মাইক্রোফোনের অনুমতি দিন।
2. **Settings, Models and set-up, Get all of them**। প্রায় ৮ GB। মাঝখানে বন্ধ হলে পরে ওখান থেকেই চলবে।
3. দ্রুত উত্তরের জন্য **Settings, Your AI** থেকে NVIDIA বা Gemini-র ফ্রি কী বসান। ধাপগুলো ওখানেই লেখা আছে।
4. বলুন "হাতের ইশারা শেখাও" বা "তুমি কী কী পারো"।

**সমস্যা হলে:** উপরের PowerShell-এর লাইনটা চালান, যেখানে `MISS` সেটাই নেই বা কাজ করছে না। কিছু না খুললে `%LOCALAPPDATA%\Jinn\server.log`-এর শেষ লাইনগুলো দেখুন।

**আপডেট:** নতুন ZIP নামিয়ে একই ফাইল আবার চালান। যা শিখেছে সব থাকবে।
