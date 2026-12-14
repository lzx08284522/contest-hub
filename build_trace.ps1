# Run from the project root. Keep Flutter's Windows shader compiler on an ASCII path.
$ErrorActionPreference='Stop'
$root=$PSScriptRoot
Set-Location $root
New-Item -ItemType Directory -Force -Path 'apps/mobile/build/web' | Out-Null
$stage=Join-Path $env:TEMP 'trace-mobile-8659d68'
New-Item -ItemType Directory -Force -Path "$stage/app" | Out-Null
foreach ($entry in 'sdk','pub'){
 $target=(Resolve-Path ".ai_cache/$entry").Path
 if (-not (Test-Path "$stage/$entry")){New-Item -ItemType Junction -Path "$stage/$entry" -Target $target | Out-Null}
 if ((Get-Item "$stage/$entry").Target -ne $target){throw 'unexpected staging target'}
}
Copy-Item -Path apps/mobile/lib,apps/mobile/test,apps/mobile/web,apps/mobile/pubspec.yaml,apps/mobile/pubspec.lock,apps/mobile/analysis_options.yaml -Destination "$stage/app" -Recurse -Force
$env:PUB_CACHE="$stage\pub"
$env:FLUTTER_ROOT="$stage\sdk\flutter"
$env:FLUTTER_SUPPRESS_ANALYTICS='true'
$env:CI='true'
$env:PATH="$env:FLUTTER_ROOT\bin;$env:PATH"
Set-Location "$stage/app"
flutter.bat pub get
if ($LASTEXITCODE -ne 0){throw 'dependency setup failed'}
dart.bat analyze lib test
if ($LASTEXITCODE -ne 0){throw 'analysis failed'}
flutter.bat test --no-pub --reporter expanded
if($LASTEXITCODE -ne 0){throw 'widget test failed'}
flutter.bat build web --no-pub --no-web-resources-cdn --no-wasm-dry-run
if($LASTEXITCODE -ne 0){throw 'web build failed'}
Copy-Item -Path 'build/web/*' -Destination "$root/apps/mobile/build/web" -Recurse -Force

