# ZIMBA speech host. Offline speech recognition and speech output using the speech engine that is
# built into Windows (SAPI). Nothing is sent over the internet and no model needs downloading.
#
# Started and stopped by the ZIMBA backend. Protocol:
#   stdout: one JSON object per line   {"type":"ready"|"wake"|"heard"|"hearing"|"speech_start"|"speech_done"|"error", ...}
#   stdin : one command per line       MODE wake | MODE command | MODE barge | MODE off | SAY <base64 utf-8 text> | STOP | QUIT
param(
    [string]$WakeWords = "zimba,zimbah,zeemba,simba,zumba",
    [double]$WakeConfidence = 0.6,
    [string]$VoiceGender = "male"
)
$ErrorActionPreference = "Stop"

# Read and write UTF-8 on the raw streams. This also works when there is no console window.
$utf8 = New-Object System.Text.UTF8Encoding($false)
$stdout = New-Object System.IO.StreamWriter([Console]::OpenStandardOutput(), $utf8)
$stdout.AutoFlush = $true
$stdin = New-Object System.IO.StreamReader([Console]::OpenStandardInput(), $utf8)

function Emit($obj) {
    $stdout.WriteLine(($obj | ConvertTo-Json -Compress))
}

# ---- engine setup -----------------------------------------------------------------------------
try {
    Add-Type -AssemblyName System.Speech
    $installed = [System.Speech.Recognition.SpeechRecognitionEngine]::InstalledRecognizers()
    if (-not $installed -or $installed.Count -eq 0) {
        throw "No offline speech recognizer is installed. Add an English speech pack in Settings > Time & language > Speech."
    }
    $info = $installed | Where-Object { $_.Culture.Name -like "en-*" } | Select-Object -First 1
    if (-not $info) { $info = $installed | Select-Object -First 1 }
    $engine = New-Object System.Speech.Recognition.SpeechRecognitionEngine($info)
    $engine.SetInputToDefaultAudioDevice()
    $synth = New-Object System.Speech.Synthesis.SpeechSynthesizer
    $synth.SetOutputToDefaultAudioDevice()

    # Prefer a male voice when one is installed (ZIMBA_VOICE_GENDER = male | female | any).
    $wanted = ("" + $VoiceGender).Trim().ToLower()
    try {
        $voices = @($synth.GetInstalledVoices() | Where-Object { $_.Enabled })
        $pick = $null
        if ($wanted -eq "female") {
            $pick = $voices | Where-Object { ("" + $_.VoiceInfo.Gender).ToLower() -eq "female" } | Select-Object -First 1
        } elseif ($wanted -eq "male" -or $wanted -eq "any") {
            $pick = $voices | Where-Object { ("" + $_.VoiceInfo.Gender).ToLower() -eq "male" } | Select-Object -First 1
        }
        if ($null -eq $pick) { $pick = $voices | Select-Object -First 1 }
        if ($null -ne $pick) { $synth.SelectVoice($pick.VoiceInfo.Name) }
    } catch { }

    $words = @($WakeWords.Split(",") | ForEach-Object { $_.Trim().ToLower() } | Where-Object { $_ })
    $choices = [System.Speech.Recognition.Choices]::new([string[]]$words)
    $builder = New-Object System.Speech.Recognition.GrammarBuilder
    $builder.Culture = $info.Culture
    $builder.Append($choices)
    $wakeGrammar = New-Object System.Speech.Recognition.Grammar($builder)
    $wakeGrammar.Name = "wake"
    $dictation = New-Object System.Speech.Recognition.DictationGrammar
    $dictation.Name = "dictation"
    $engine.LoadGrammar($wakeGrammar)
    $engine.LoadGrammar($dictation)

    Register-ObjectEvent -InputObject $engine -EventName SpeechRecognized -SourceIdentifier "zimba.rec" | Out-Null
    Register-ObjectEvent -InputObject $engine -EventName SpeechHypothesized -SourceIdentifier "zimba.hyp" | Out-Null
    Register-ObjectEvent -InputObject $synth -EventName SpeakCompleted -SourceIdentifier "zimba.spoke" | Out-Null
    $engine.RecognizeAsync([System.Speech.Recognition.RecognizeMode]::Multiple)
} catch {
    Emit @{ type = "error"; where = "start"; message = $_.Exception.Message }
    exit 2
}

# ---- state ------------------------------------------------------------------------------------
$script:mode = "wake"          # wake: listen for the wake word | command: take dictation | off: ignore speech
$script:speaking = $false
$script:activePrompt = $null
$script:ignoreUntil = [DateTime]::MinValue
$script:quit = $false
$wakePatterns = @($words | ForEach-Object { [regex]::Escape($_) })
# The wake word must open the phrase ("Zimba ..." or "Hey Zimba ..."), so it is not triggered mid-sentence.
$wakeRegex = '^(?:(?:hey|ok|okay)\s+)?(?:' + ($wakePatterns -join '|') + ')(?:[\s,.]+(?<rest>.*))?$'

function Set-Mode($name) {
    if ($name -notin @("wake", "command", "barge", "off")) { return }
    $script:mode = $name
    # Barge mode accepts the wake phrase only. The dictation grammar may
    # still report a full utterance, but its result is discarded unless it
    # begins with the configured wake phrase in Handle-Recognized.
    $wakeGrammar.Enabled = ($name -eq "wake" -or $name -eq "barge")
}

function Handle-Recognized($e) {
    if ([DateTime]::UtcNow -lt $script:ignoreUntil) { return }
    if ($script:mode -eq "off") { return }
    $result = $e.Result
    $text = ("" + $result.Text).Trim().ToLower()
    if (-not $text) { return }
    $confidence = [math]::Round([double]$result.Confidence, 2)

    if ($script:mode -eq "barge") {
        # Interrupt playback only when the wake phrase is confidently recognized.
        # General dictation is ignored; a dictation result is used only if it
        # begins with the configured wake phrase (for same-breath commands).
        if ($result.Grammar.Name -eq "wake" -and $confidence -ge $WakeConfidence) {
            Stop-Speech
            $script:speaking = $false
            $script:activePrompt = $null
            Set-Mode "off"
            Emit @{ type = "wake"; source = "voice"; confidence = $confidence; rest = "" }
        } elseif ($result.Grammar.Name -eq "dictation" -and $confidence -ge $WakeConfidence -and $text -match $wakeRegex) {
            # Some recognizers return a full phrase through dictation instead
            # of the constrained wake grammar. Preserve a same-breath command.
            $rest = ("" + $Matches["rest"]).Trim()
            Stop-Speech
            $script:speaking = $false
            $script:activePrompt = $null
            Set-Mode "off"
            Emit @{ type = "wake"; source = "voice"; confidence = $confidence; rest = $rest }
        }
    } elseif ($script:speaking) {
        return
    } elseif ($script:mode -eq "wake") {
        if ($result.Grammar.Name -eq "wake") {
            if ($confidence -ge $WakeConfidence) {
                Set-Mode "off"
                Emit @{ type = "wake"; source = "voice"; confidence = $confidence; rest = "" }
            }
        } elseif ($text -match $wakeRegex) {
            # Heard inside ordinary dictation, so "Zimba open notepad" works in one breath.
            $rest = ("" + $Matches["rest"]).Trim()
            Set-Mode "off"
            Emit @{ type = "wake"; source = "voice"; confidence = $confidence; rest = $rest }
        }
    } elseif ($script:mode -eq "command") {
        if ($result.Grammar.Name -eq "dictation" -and $confidence -ge 0.3) {
            Set-Mode "off"
            Emit @{ type = "heard"; text = $text; confidence = $confidence }
        }
    }
}

function Handle-Hypothesized($e) {
    # Stream partial words to the page while listening, so the user can see and
    # correct what was recognized before it is sent.
    if ([DateTime]::UtcNow -lt $script:ignoreUntil) { return }
    if ($script:mode -ne "command" -or $script:speaking) { return }
    try {
        $text = ("" + $e.Result.Text).Trim()
        if (-not $text) { return }
        $confidence = [math]::Round([double]$e.Result.Confidence, 2)
        Emit @{ type = "hearing"; text = $text; confidence = $confidence }
    } catch { }
}

function Handle-SpeakCompleted($e) {
    if (-not $script:speaking) { return }
    if ($null -ne $script:activePrompt -and $e.Prompt -ne $script:activePrompt) { return }  # an older, cancelled prompt
    $script:speaking = $false
    $script:activePrompt = $null
    $script:ignoreUntil = [DateTime]::UtcNow.AddMilliseconds(700)  # skip the tail of our own voice
    Emit @{ type = "speech_done" }
}

function Stop-Speech {
    $script:activePrompt = $null
    $synth.SpeakAsyncCancelAll()
}

function Handle-Command($line) {
    $line = ("" + $line).Trim()
    if (-not $line) { return }
    $name, $arg = $line -split " ", 2
    switch ($name.ToUpper()) {
        "MODE" { Set-Mode ("" + $arg).Trim().ToLower() }
        "SAY" {
            $text = $utf8.GetString([Convert]::FromBase64String(("" + $arg).Trim()))
            if ($text) {
                Stop-Speech
                $script:speaking = $true
                # Enable wake-only recognition while speaking for hands-free interruption.
                if ($script:mode -ne "off") { Set-Mode "barge" }
                $script:activePrompt = $synth.SpeakAsync($text)
                Emit @{ type = "speech_start" }
            }
        }
        "STOP" {
            if ($script:speaking) {
                Stop-Speech
                $script:speaking = $false
                $script:ignoreUntil = [DateTime]::UtcNow.AddMilliseconds(400)
                Emit @{ type = "speech_done" }
            }
        }
        "QUIT" { $script:quit = $true }
    }
}

Emit @{ type = "ready"; recognizer = $info.Culture.Name; words = $words }

# ---- main loop: poll queued engine events and stdin from this one thread ----------------------
$readTask = $stdin.ReadLineAsync()
$running = $true
try {
    while ($running) {
        foreach ($ev in @(Get-Event)) {
            try {
                if ($ev.SourceIdentifier -eq "zimba.rec") { Handle-Recognized $ev.SourceEventArgs }
                elseif ($ev.SourceIdentifier -eq "zimba.hyp") { Handle-Hypothesized $ev.SourceEventArgs }
                elseif ($ev.SourceIdentifier -eq "zimba.spoke") { Handle-SpeakCompleted $ev.SourceEventArgs }
            } catch {
                Emit @{ type = "error"; where = "event"; message = $_.Exception.Message }
            }
            Remove-Event -EventIdentifier $ev.EventIdentifier
        }
        if ($readTask.IsCompleted) {
            $line = $readTask.Result
            if ($null -eq $line) { break }  # the backend closed the pipe, so shut down
            try { Handle-Command $line; if ($script:quit) { $running = $false } } catch {
                Emit @{ type = "error"; where = "command"; message = $_.Exception.Message }
            }
            $readTask = $stdin.ReadLineAsync()
        }
        Start-Sleep -Milliseconds 30
    }
} finally {
    try { $engine.RecognizeAsyncCancel() } catch { }
    try { $synth.SpeakAsyncCancelAll() } catch { }
    try { $engine.Dispose(); $synth.Dispose() } catch { }
}
