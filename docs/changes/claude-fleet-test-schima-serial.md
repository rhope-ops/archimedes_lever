PATCH
scripts/fleet_test.sh: the lanes of the apps in FLEET_SERIAL_APPS (default: schima) run after the other lanes, one at a time (Schima single-instance lock). Every lane gets POWERSHELL_TELEMETRY_OPTOUT=1, also a baseline lane at a kit before v2.1.0. Kit-only script: a project does nothing.
