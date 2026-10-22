# Builds CloudSim 5.0 from its official tag and then the CEEM-ML simulator (fat jar simulator/target/ceem-sim.jar).
# Usage:  .\scripts\build_simulator.ps1 [-SkipTests]
param([switch]$SkipTests)
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$cs = Join-Path $root 'simulator\third_party\cloudsim-5.0'
$expected = '6790fecd4b390af92891b1917c3b7f158ee917c2'   # tag 5.0 of Cloudslab/cloudsim (D-01)

if (-not (Test-Path $cs)) {
    git clone --depth 1 --branch 5.0 https://github.com/Cloudslab/cloudsim.git $cs
    if ($LASTEXITCODE -ne 0) { throw 'git clone of CloudSim tag 5.0 failed' }
}
$head = (git -C $cs rev-parse HEAD).Trim()
if ($head -ne $expected) { throw "CloudSim checkout is $head, expected tag 5.0 = $expected" }

# The tag's POMs still say version 4.0; build them unmodified, then install the jar under version 5.0.
mvn -B -q -f "$cs\pom.xml" -pl modules/cloudsim,modules/cloudsim-examples -am "-DskipTests" "-Dmaven.javadoc.skip=true" install
if ($LASTEXITCODE -ne 0) { throw 'CloudSim 5.0 build failed' }
mvn -B -q install:install-file "-Dfile=$cs\modules\cloudsim\target\cloudsim-4.0.jar" "-DgroupId=org.cloudbus.cloudsim" `
    "-DartifactId=cloudsim" "-Dversion=5.0" "-Dpackaging=jar" "-DgeneratePom=true"
if ($LASTEXITCODE -ne 0) { throw 'installing CloudSim 5.0 into the local Maven repository failed' }

$testFlag = if ($SkipTests) { '-DskipTests' } else { '-DskipTests=false' }
mvn -B -q -f "$root\simulator\pom.xml" $testFlag package
if ($LASTEXITCODE -ne 0) { throw 'simulator build/tests failed' }
Write-Host "OK: $root\simulator\target\ceem-sim.jar (CloudSim 5.0 @ $expected)"
