PATCH
nipr_guard.py now also blocks the tnc alias, the -Cn and -Compu* forms of -ComputerName, the .NET NetworkInformation.Ping class, net user/group/localgroup/accounts/share/session, relative Graph paths for users, groups and devices, and Get-PnPSiteSearchQueryResults. Start-Job is added later, after Ion moves its web scan to the shared runspace helper.
A project that fails the guard must change that code; the guard only gets stricter.
