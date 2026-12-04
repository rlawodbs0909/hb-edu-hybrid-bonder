# HB-EDU 영상 내레이션 생성: 같은 폴더의 cue_XX.txt를 Windows 한국어 음성으로 cue_XX.wav로 저장합니다.
$ErrorActionPreference = 'Stop'
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$log = Join-Path $here 'voice_log.txt'
"start $(Get-Date)" | Out-File $log -Encoding utf8
Add-Type -AssemblyName System.Speech
$s = New-Object System.Speech.Synthesis.SpeechSynthesizer
$voices = $s.GetInstalledVoices() | ForEach-Object { $_.VoiceInfo }
"voices: " + (($voices | ForEach-Object { "$($_.Name) [$($_.Culture)]" }) -join '; ') | Out-File $log -Append -Encoding utf8
$ko = $voices | Where-Object { $_.Culture.Name -like 'ko*' } | Select-Object -First 1
if (-not $ko) {
  "NO_KOREAN_VOICE" | Out-File $log -Append -Encoding utf8
  Write-Host "한국어 음성이 없습니다. 설정 > 시간 및 언어 > 음성에서 한국어 음성을 추가한 뒤 다시 실행해 주세요."
  Read-Host "Enter를 누르면 닫힙니다"; exit 1
}
$s.SelectVoice($ko.Name); $s.Rate = 1
"using $($ko.Name)" | Out-File $log -Append -Encoding utf8
Get-ChildItem $here -Filter 'cue_*.txt' | Sort-Object Name | ForEach-Object {
  $text = Get-Content $_.FullName -Raw -Encoding UTF8
  $wav = [IO.Path]::ChangeExtension($_.FullName, '.wav')
  $s.SetOutputToWaveFile($wav); $s.Speak($text.Trim()); $s.SetOutputToNull()
  "ok $($_.Name)" | Out-File $log -Append -Encoding utf8
  Write-Host "생성: $([IO.Path]::GetFileName($wav))"
}
"DONE" | Out-File $log -Append -Encoding utf8
Write-Host "완료. 이 창을 닫아도 됩니다."
Start-Sleep 3
