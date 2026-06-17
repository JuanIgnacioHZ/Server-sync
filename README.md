# Basic-server-sync
Script for syncing directories between my home server and local devices

It was developed a few years back to let me work on different devices.

It runs on Linux and relies on ssh and rsync for the security and data transfer.

The software expects a configuration file at ```~/.config/basicServerSync/config.json``` with the following structure:

```
{
	"Server": {
		"ip": Server address,
		"remote_dir": Remote route to store the directories to sync,
		"remote_usr": Server user,
		"remote_grp": Server group,
		"rsync_exclude": {
			"0": "pattern_0",
			"n": "pattern_n"
			}
		},
	"Directorios": {
		"0": "dir_0",
		"n": "dir_n"}, 
	"hostname_0": {"ssh_key": ssh_key route for hostname_0,
		"0": "local path to dir_0",
		"n": "local path to dir_n"},
	"hostname_n": {"ssh_key": ssh_key route for hostname_n,
		"0": "local path to dir_0",
		"n": "local path to dir_n"}
}
```
