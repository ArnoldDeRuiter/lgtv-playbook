# USB stick: each app links it, no loop on the TV

Since 2026-12-29 (commit `a3f4fcd`, "Remove the RetroArch USB bind loop").

## The problem

webOS runs each app in a closed-off folder of its own (a jail), `/var/palm/jail/<app id>`. A stick that is mounted after that folder was made
is an empty folder for the app.

## Before: a loop

The boot hook `/var/lib/webosbrew/init.d/60-retroarch-usb` ran all the time. Every 5 seconds it looked which sticks were mounted, compared them
with what RetroArch's jail showed, and ran `mount --bind` when they differed.

## Why it went

- It started about five small commands every 5 seconds, day and night, also when nobody played. With the five games added it would have been
  about twenty.
- Every app that reads the stick had to be added to its list.
- It was one more root process, boot hook, pid file and log file on the TV to look after.

What it cost in processor time was never measured. It was probably little; the gain is mostly that nothing runs when nothing is needed. The log
only got a line when a stick was linked or released, so it was never big.

## Now: the app asks

At its own start, an app asks Homebrew Channel, which has root, to link the stick into its jail:

```
luna://org.webosbrew.hbchannel.service/exec
```

The command does what the loop did, once: release links whose stick is gone, and `mount --bind` each stick the jail doesn't show yet.

| App | When it asks |
| --- | --- |
| Four Swords, Jazz 1, 2, 3 and GBA | only if it can't find its game; waits up to 3 seconds and looks again |
| RetroArch test build, `com.retroarch.webos.test` | at every start, without waiting |
| RetroArch from Homebrew Channel, `com.retroarch.webos` | **not yet**: waits for [libretro/RetroArch#20446](https://github.com/libretro/RetroArch/pull/20446) |

Tested on this TV with the loop gone and the stick hidden before each start: all five games and the RetroArch test build got it.

## Good to know

- A stick plugged in while an app is running shows up after that app is started again.
- The normal RetroArch may show an empty stick until the pull request is in a release. Then restart the TV with the stick in, or link it by hand:

  ```sh
  ssh tvtje 'mount --bind /tmp/usb/sda/sda /var/palm/jail/com.retroarch.webos/tmp/usb/sda/sda'
  ```

- Homebrew Channel only answers the app's own program: the TV ties that right to the program's path. A renamed program or a script around it is
  refused.
- To get the loop back: `git show a3f4fcd^:ansible/files/60-retroarch-usb`, and undo `a3f4fcd` in `ansible/site.yml`.
