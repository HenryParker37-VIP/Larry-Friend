# Larry Friend · Windows + Android

**[Tải ZIP đầy đủ](https://github.com/HenryParker37-VIP/Larry-Friend/releases/download/v0.3.0/LarryFriend-Windows-Android.zip)** · [Hướng dẫn tiếng Việt](BAT-DAU.md) · [Prompt cho trợ lý AI](PROMPT-AI-VI.txt)

Public preview. The release ZIP includes the unsigned APK and a Vietnamese Windows assistant. It asks before local signing, TLS provisioning or USB forwarding. The friend controls all keys. Android installation and end-to-end operation still need device testing.

Larry Friend 0.3 runs independent daily research, evidence review, goal tracking and memory retrieval on the owner's Windows PC. The Android app controls it over USB. No Telegram, shared Larry server, login account or cloud service is required. No automated account access, browser control, code execution, model training, self-deployment or repository changes are implemented.

## Conversation preferences

Use the 0.3 Android app and server together. On first connection, choose both display names, primary purpose, tone and response to personal sharing. Skip to use defaults. **Cách trò chuyện** lets you edit or clear these choices. They are stored in the Windows SQLite database, separate from ownership, and supplied to interactive local model requests. Daily briefings exclude the profile. Existing daily model users must reconfirm the updated scope.

Ordinary chat sends the previous question and up to 2,000 characters of its reply from phone memory for one follow-up. **Trò chuyện mới** clears that context. The service does not store transcripts. Your model server may log requests. Style preferences are guidance, not guaranteed model behavior.

## Source and trust boundaries

Adapted the owner-goal schema, active-goal selection and lifecycle from LARRY OS `larry_os/reasoning/goal_hierarchy.py`. Replaced the original identity default, singleton, storage and dependencies. The Telegram dispatcher's status, report and pending views informed the client. No original runtime, operator IDs, private configuration, sessions, model data or backups are bundled. New transport and review code use Python's standard library and Android APIs.

Only a confirmed matching pending ID and title can become active. Approving a goal includes it in research if the owner has enabled daily review. No proposed task is executed. Completion records the owner's statement. The server trusts the authenticated operator, so anyone holding the session password with loopback access can submit decisions directly. No separate approver or tamper-proof audit is provided. Up to 50 open goals. History persists locally, including rejected items. The report shows the last ten transitions. Protect the Windows user profile and disk. The owner name guards against accidental reuse, and does not secure the database against local file access.

## Windows setup for the friend

These are future steps on the friend's own equipment. Obtain permission before any credential creation, installation, USB debugging or port mapping. No shared keys are provided.

1. Use a dedicated Windows account and a trusted checkout. Prerequisites are Python 3.10+ with SQLite, Android platform-tools and a trusted Android 8+ phone. Run PowerShell from this folder. Check the service with `py -3 -B -m unittest -v`.
2. Create a private folder with `New-Item -ItemType Directory -Force "$env:LOCALAPPDATA\LarryFriend"`. Supply your own TLS certificate and matching PEM private key there as `server.crt` and `server.key`. Use a dedicated self-signed server leaf with IP SAN 127.0.0.1. If authorized and OpenSSL 1.1.1+ is already available, one way to provision them once in an empty folder is

```powershell
Push-Location "$env:LOCALAPPDATA\LarryFriend"
try {
  if ((Test-Path server.key) -or (Test-Path server.crt)) { throw "Existing identity. Stop." }
  openssl req -x509 -newkey rsa:3072 -sha256 -days 365 -subj "/CN=LarryFriend" -addext "subjectAltName=IP:127.0.0.1" -addext "basicConstraints=critical,CA:FALSE" -addext "extendedKeyUsage=serverAuth" -keyout server.key -out server.crt
} finally { Pop-Location }
```

Keep the key encrypted and private. Copy only the public `server.crt` to the phone over a trusted cable. Select it directly in Larry. No system CA installation is needed. Replace expired certificates on both devices.

3. Start `py -3 server.py --owner "Your chosen name"`. Enter your key passphrase if prompted and a unique high-entropy session password of 20–128 printable ASCII characters without spaces. Use the same owner spelling on restart. Use a separate Windows account for another owner. The service binds only to 127.0.0.1 port 18763. Do not expose it to the LAN or open firewall ports.
4. Optional advice requires a trusted, already-running local Ollama service with a locally installed model and cloud functionality disabled. Append `--model YOUR_LOCAL_TAG` only after verifying that environment. The application sends the current question and optional chat preferences and context to loopback port 11434. It cannot enforce the model server's logging or network policy. Leave off this flag for fully standalone planning.
5. Once the signed app is installed, authorize USB debugging only on your trusted PC. With one device connected run `adb reverse tcp:18763 tcp:18763`. Choose the public certificate in Larry, enter the session password and connect. Confirm the displayed owner. USB mapping may need repeating after reconnect. No Wi-Fi mode.
6. Disconnect clears the client form. Ctrl+C on the PC stops the service, including access by other clients, and leaves the database intact. Remove the mapping with `adb reverse --remove tcp:18763`, revoke debugging authorization and disable debugging when finished. Reconnect after rotation or process loss. Refresh after a timeout before repeating a write.

## Research and learning

The worker runs only while the Windows service is open. The first installation starts paused. The design adapts Larry's discovery, investigation, knowledge store, scheduler, sanitizer and proposal review workflows. Only the approved inputs below are read. Evidence stays unverified until reviewed. Retaining it records the owner's preference and does not establish truth.

1. For an offline trial put a non-sensitive UTF-8 file named `notes.txt` under `%LOCALAPPDATA%\LarryFriend\Sources`. Use a normal local folder without links. For example, write “Orchard irrigation reduces seasonal evaporation.” Start the service with `py -3 server.py --owner "Your chosen name" --source notes.txt`. No source folder is scanned.
2. Propose and approve “Orchard” on the phone. In **Research & memory** check the exact list, then enable daily review. All active goals and later approvals are included. The first eligible scan starts within about ten seconds. Refresh the queue to see the excerpt, goal, source and date. The phone can disconnect while the PC works.
3. Retain or dismiss each finding. Search memory for “irrigation”. Retention lets future scans rank related passages using terms from the latest 20 retained findings per goal. Each scan selects a new relevant passage per goal and source. It records gaps and proposes source review when a goal lacks evidence. Retained items can lead to a pending follow-up goal. Approval remains separate. Removing a finding clears its text and cached briefing. Metadata and a digest remain for deduplication. This is not secure erasure.
4. For optional public discovery add another `--source` with a trusted, exact public HTTPS page including its path. Use only pages you have permission to poll. Up to five sources total. No credentials, queries, custom ports, redirects, downloads of software, links followed, cookies or search terms sent. The site sees the PC request and IP address. Only public IPv4 destinations and UTF-8 plain text or HTML up to 256 KiB are supported. Pages needing scripts, login or compression can fail. Heuristic filters cannot guarantee safe or accurate content. Review every excerpt as untrusted.
5. With a trusted local model configured, **Ask with memory** sends up to three matching retained findings with the question after confirmation. Ordinary chat omits retained evidence. Optionally add `--daily-brief` alongside `--model` to compare up to five retained active-goal findings and suggest a next step on each eligible scan. Reconfirm the displayed scope on the phone. The model receives sources and excerpts. Neither model outputs nor source text enter an action dispatcher.
6. **Pause research** persists across restart. A request already sent may finish, but a paused cycle cannot commit further findings. Stop the PC service with Ctrl+C for a hard stop. Changing source selection or the daily model configuration pauses research. Otherwise consent survives restart. Scans run at most once per 24 hours, with one overdue pass on restart. Time is reserved at scan start, so errors and interruptions can delay retry until the next day. Limit of ten new findings per pass and 40 pending. Review shows eight recent items, pending first. Search returns five retained matches. The research view shows ten recent events from a rolling 200. All data resides in the friend's SQLite database. Back it up privately before upgrading. Do not check it into Git.

## Build and sign on Windows

Use JDK 17, SDK platform 35 and build-tools 35.0.0 already provisioned. Set JAVA_HOME and ANDROID_HOME for the current shell to their actual installation roots. No Gradle or dependency downloads. From the project root run

```powershell
py -3 build.py
if ($LASTEXITCODE -ne 0) { throw "Build failed" }
$tools = "$env:ANDROID_HOME\build-tools\35.0.0"
& "$tools\apksigner.bat" sign --ks "$env:LOCALAPPDATA\LarryFriend\release.jks" --out LarryFriend.apk LarryFriend-unsigned.apk
if ($LASTEXITCODE -ne 0) { throw "Signing failed" }
& "$tools\apksigner.bat" verify --verbose --print-certs LarryFriend.apk
```

Signing requires the friend's own existing Android signing keystore, separate from TLS. Keep it outside Git and retain it for updates. Only after successful verification and device approval, install with `adb install LarryFriend.apk`. The unsigned file alone cannot be installed.

## Review and verification

Built offline on macOS using JDK 17 and SDK 35. Checked alignment, package, launcher, manifest permission and DEX class. Twenty-four Python 3.9 tests cover synthetic SQLite state, approval and replay controls, limits, owner isolation, in-memory HTTP, a real threaded local-file scan, daily scheduling, restart, pause, adaptive retrieval and mocked setup commands and mocked web/model behavior. No live public pages were requested. No live TLS, real model, Windows, signing, device, emulator, USB, screen layout or accessibility verification. Java compilation reports deprecated platform APIs.

On your own devices, test a wrong certificate and password, confirm no goals are disclosed, then connect with the correct pair. Propose two goals, cancel one review, reject one and approve the other. Restart and check persistence, mark complete, check activity, then stop the server and confirm refresh fails. Check large fonts and screen rotation. Verify model advice only with an approved local model.

Keep runtime data, credentials, keystores, local configuration and signed builds out of version control. The public repository contains source only. The release ZIP adds the unsigned APK.
