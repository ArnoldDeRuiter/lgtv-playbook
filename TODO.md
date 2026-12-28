# TODO

- [x] 2026-11-08: TV syslog to the PiKVM receiver. `ansible/site.yml` sets only the keys in `glasshouse_config` of `/var/lib/tvweb/config.json` (`glasshouse_config` var, sources `system`, `glasshouse` and `kernel`) and restarts tvweb when it changed. Logs land in pikvm `logs/lgtv/`; pikvm syslog-ng reparses Glasshouse's RFC 5424 lines (`p_rfc5424`).
- [x] 2026-12-27: no TV logs on pikvm while the TV's clock is wrong: Glasshouse sends nothing before 2026 (`CLOCK_FLOOR_MS` in its `server/lib/syslog.js`). Seen 2026-12-27 after a cold boot: clock at 2023-01-01, `useNetworkTime` false, MQTT to Home Assistant down too (`certificate is not yet valid`). No setting of the forwarding is wrong. Fixed with Glasshouse's own `ntp` setting: `ntp` in `glasshouse_config`, time from Unraid (`192.168.1.100`).

## LeanTube (YouTube client) - install

- [x] 2026-12-27: [LeanTube](https://github.com/hyperpuncher/leantube) 0.20.1 (`org.hyperpuncher.leantube`) installed from its GitHub release, checksum checked, no service and no install scripts in the package. Not opened yet.
- [x] 2026-12-28: updated to 0.21.0 the same way.
- [ ] Videos stop after 30 to 60 seconds, or right after a jump. Not a crash: YouTube answers the next piece with HTTP 403, a new link is refused too (`player failure stage=reader reader=-5` in `/tmp/leantube.log` on the TV). Same as [issue 6](https://github.com/hyperpuncher/leantube/issues/6), open. Seen with 0.20.1 and 0.21.0. To try: signing in, because LeanTube then asks YouTube as a TV (`TV_Samsung`) instead of as `visionos` (`resolve` in its `src/youtube/client.odin`). Not tested.
- [ ] For updates: in Homebrew Channel, Settings, Repositories, add `https://leantube.app/webos`.

## Bluetooth does not always start (remote without pointer)

2026-12-27, evening: the pointer worked, but dropped out about every 10 seconds. The whole Wi-Fi/Bluetooth chip (`usb 7-1`, MediaTek) left the USB bus and came back, and `webos-bluetooth-service` crashed each time: 721 times in 2 hours 28 minutes. Taking the Philips stick out of the running TV did not help. After a power cut at the socket (Home Assistant), without the stick: no dropout in the first 3 minutes, with the AX88179 in. Not known yet: whether the power cut or the missing stick did it, and whether it lasts (on 2026-12-17 the first dropout came about 85 minutes after the start).

Count since the start, on the TV: `systemctl show webos-bluetooth-service -p NRestarts` and `cat /sys/bus/usb/devices/7-1/devnum` (2 = never dropped out).

- [ ] Try these in order, and write down after each one whether the pointer comes back:
  1. Fresh batteries in the remote (the last stored level was 52%).
  2. Unplug the TV, remove both USB devices (Philips stick, AX88179 network adapter), hold the power button on the TV itself for 30 seconds, wait a minute, plug it in again. Unplugging alone was tried on 2026-12-27; holding the button and removing the USB devices were not.
  3. Wait 5 minutes after turning on, then press the wheel (OK) while pointing at the TV.
  4. Still failing at startup: LG support, as a hardware fault.

**What the logs say (2026-12-27, times in UTC as the TV writes them):** the TV's own Bluetooth chip (MediaTek, internal USB) often fails to load its firmware: `btmtk load rom patch failed!`, USB errors -71 and -110. This happened on 2026-12-22, 26 and 27. It is not dead: on 2026-12-27 it failed from 13:04 to 13:08, then loaded, and the remote (MR25GA) connected over Bluetooth at 13:08, 13:11 and 13:13. On 2026-12-22 it failed from 19:23 to 19:27 and the remote connected at 19:53. While it fails, the remote only works over infrared: no pointer, no microphone.

Weak batteries can make the remote drop out, but cannot cause these firmware errors, which are inside the TV. Do not unpair the remote (hold Back and Home) while the chip fails: pairing again needs Bluetooth.

Check from pikvm: `grep -E "BLUETOOTH HID.*MR25|btmtk load rom patch failed" logs/lgtv/YYYY-MM-DD.log`. General tips: https://thetechgorilla.com/lg-tv-remote-not-working/

## Hue Sync (LG TV app) - decide, then install and set up

- [ ] Decide whether Hue Sync is worth it here; only then buy/install. Checked 2026-11-08, nothing bought or installed yet.

**What it is:** Philips' own *Hue Sync TV* app from the LG Content Store. The TV analyses its own picture and drives Philips Hue colour lights in real time (a Hue Entertainment area), for every source: built-in apps (F1TV, Netflix, ...) and HDMI. No HDMI Sync Box needed. Once installed, Glasshouse adds a `switch.lg_g5_huesync` to HA (start/stop syncing), so it can go on the LG G5 dashboard or into automations.

**Requirements:**
- LG TV on webOS 24 or later: the G5 (webOS 26) qualifies.
- A **Philips Hue Bridge** plus at least one **colour-capable Hue light** in an Entertainment area. The app talks only to the Bridge's Entertainment API.
- Internet, and a paid app bought on the TV (one-off and/or subscription per Philips' pages, tied to this one TV, 14-day refund). Check the current price on the TV before buying.

**Does it work with just HA + Zigbee2MQTT? No.** There is no Hue Bridge here (the Hue dimmer is paired to Zigbee2MQTT, see pikvm-playbook `automations.yaml`). Lights paired to Z2M are invisible to Hue Sync. Options:
1. Buy a Hue Bridge and move the Hue colour lights that should sync from Z2M to the Bridge. HA keeps controlling them through its Philips Hue integration (local API), but they leave Z2M, so Z2M groups/automations that use them must move to the Hue entities. Non-Hue Zigbee bulbs can't join the Entertainment sync.
2. Skip Hue Sync and finish the local, free Ambilight pipeline that's already half deployed: PicCap (on the TV) -> Hyperion.NG (pikvm) -> WLED strip, see pikvm-playbook `docs/ambilight-setup.md`. No cloud, no subscription. Driving Z2M bulbs from it is not built in and would need separate research.

**Gain vs. option 2:** official, zero-maintenance, works on DRM apps/HDR the TV can see, and HA control via Glasshouse. Cost: Bridge + app, cloud account, and moving lights off Z2M.

## Glasshouse sensors this G5 doesn't get (checked 2026-11-08)

- [ ] Optional upstream Glasshouse issue (draft only, Captain posts): **Ambient Light** never appears because Glasshouse asks `com.webos.service.tv.display/getLightSensorData`, and on webOS 10 that service doesn't exist ("Service does not exist"). LG OLEDs normally have an ambient light sensor for automatic brightness (not verified on this G5), so it is likely there behind an API Glasshouse doesn't know. Finding the webOS 10 equivalent would need luna-service research first.
- GPU Clock: Glasshouse reads `gpu pll out` from `/proc/lg/sys/status`, which this SoC doesn't print. The GPU's devfreq node (`/sys/class/devfreq/f5000000.gpu`) shows a single fixed 700 MHz (`available_frequencies` = 700000000), so the sensor would be a constant: nothing to do.
