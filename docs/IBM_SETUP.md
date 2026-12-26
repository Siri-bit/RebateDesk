# Connect IBM watsonx Assistant

The app works locally first. This optional path uses an IBM Cloud watsonx Assistant service, the v2 stateless message endpoint and seven single-step actions. It does not configure watsonx Orchestrate, IBM Consulting Advantage, IDCP or Odoo. Only the HTTP contract has been tested here with mocks. Use the smoke test below to verify your own instance.

## 1. Set up a separate demo assistant

Open the [IBM Cloud catalog entry](https://cloud.ibm.com/catalog/services/conversation), which may appear as **watsonx Orchestrate (formerly Assistant)**. This connector needs access to the Assistant builder and compatible Assistant v2 API credentials. On upgraded instances look under **Active inventory → Assistants**. It does not use the separate Orchestrate agent API. Confirm plan availability and charges in your account before creating resources. Use a new, empty, English-language assistant. Keep the draft environment for this demo. Avoid overwriting any existing assistant.

1. Open the main **Actions** page. Use the option to upload **intents as actions**. Select `data/intents.csv` from this project. This is the two-column UTF-8 phrases file, without a header. The global backup/restore screen expects a different JSON format.
2. You should have seven actions. If CSV migration isn't available in your interface, create seven actions manually and add several example phrases per label from the CSV.
3. Open each action and add a single unconditional step. Enter the exact plain text from the right column in **Assistant says**. Leave the response free of formatting, punctuation and greetings. Set **And then** to **End the action**. Save and wait for training.
4. Preview each action in IBM. The raw response should be a short label. The Python application turns that label into a customer-specific answer.

| Action shown in IBM | Response text |
| --- | --- |
| balance | `balance` |
| next tier | `next_tier` |
| formula | `formula` |
| ledger | `ledger` |
| settlement | `settlement` |
| statement | `statement` |
| simulate | `simulate` |

## 2. Start with the guided Windows check

1. Stop any previous local demo with Ctrl+C. Double-click **Connect_IBM.bat** in this project. It calls the same local environment setup as the ordinary launcher.
2. Enter the service URL including its instance path, assistant ID, draft environment ID and the service API key at the prompts. The API key is hidden. Enter it in your own terminal only. Do not paste it into a chat, repository, document or screenshot.
3. The launcher sends seven fictional questions. Only a 7/7 direct check starts the app in IBM mode. Otherwise the script stops and prints the failed checks. Successful checks apply to those seven questions only.
4. Ask about the next tier and check the source below the answer. An IBM label means that request used the cloud. If a later question falls back to the local classifier, the app marks it as a fallback.
5. Stop with Ctrl+C. To use the local classifier again, open **Start_Windows.bat** instead.

## Alternative setup using PowerShell

Run the local launcher once to populate .venv. Stop the server. In a new PowerShell window in the extracted folder, paste the following commands. Enter the requested values at the prompts. Get the service URL and API key from your IBM Cloud service credentials. Get the assistant ID and draft environment ID from the assistant and environment API details. The two IDs are different.

```powershell
$env:WATSON_URL = Read-Host 'IBM Cloud service URL including /instances/your-id'
$env:WATSON_ASSISTANT_ID = Read-Host 'Assistant ID'
$env:WATSON_ENVIRONMENT_ID = Read-Host 'Draft environment ID'
$secret = Read-Host 'IBM API key' -AsSecureString
$env:WATSON_APIKEY = [System.Net.NetworkCredential]::new('', $secret).Password
$env:REBATE_MODE = 'ibm'
.\.venv\Scripts\python.exe check_ibm.py
```

The service URL should look like `https://api.us-south.assistant.watson.cloud.ibm.com/instances/YOUR_INSTANCE_ID`. Use your region. Do not append the message endpoint yourself. The adapter only accepts public IBM Cloud Assistant hostnames ending in `.assistant.watson.cloud.ibm.com`. It uses HTTP Basic with username apikey over HTTPS. Other hosting arrangements require a different adapter.

The check sends seven sample questions directly to your service. It bypasses local fallback. A 7/7 result verifies those seven paths in that environment. It is a smoke test, not a general accuracy measurement. A 401 or 403 usually means credentials or access need review. For a 404 compare the service URL and both IDs to the same instance. If you see help instead of the expected label, check the step text, environment and training state.

## Verify the PowerShell setup

In that same PowerShell window run the following command.

```powershell
.\.venv\Scripts\python.exe launch.py
```

Ask “How far am I from the next tier?” in the browser. Look below the answer for **IBM watsonx Assistant**. If the label shows **Local fallback**, the local model answered. Check the IBM step text or run the smoke test again. Each request is independent. The app sends your question text to IBM in this mode, including any numbers or names you type. It does not attach ledger rows or send uploaded company files. Use fictional examples only.

Stop with Ctrl+C. Close this terminal to clear the session settings, or run the following commands.

```powershell
Remove-Item Env:WATSON_APIKEY, Env:WATSON_URL, Env:WATSON_ASSISTANT_ID, Env:WATSON_ENVIRONMENT_ID, Env:REBATE_MODE
Remove-Variable secret
```

Keep credentials out of source code, commits, screenshots and chat messages. Do not claim live IBM experience until you actually configure and verify it.

## IBM documentation

- [Importing intents as actions](https://cloud.ibm.com/docs/watson-assistant?topic=watson-assistant-upload-download-actions)
- [Adding responses](https://cloud.ibm.com/docs/watson-assistant?topic=watson-assistant-respond)
- [Ending a step](https://cloud.ibm.com/docs/watson-assistant?topic=watson-assistant-step-what-next)
- [Assistant v2 REST reference](https://cloud.ibm.com/docs/apis/assistant-v2)

- [IBM upgrade notes and navigation](https://cloud.ibm.com/docs/watson-assistant?topic=watson-assistant-watson-assistant-release-notes)
