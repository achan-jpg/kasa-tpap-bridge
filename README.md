# Kasa TPAP Bridge 0.1.0

Unofficial custom integration for Kasa switches. It carries a private copy of
python-kasa from the unmerged PR #1592 and leaves the built-in `tplink`
integration and its library untouched. It has been tested on real switches with
Home Assistant 2026.12.0.

Firmware is detected on every (re)connect:

| Switch | Expected protocol | Status |
|---|---|---|
| HS200 hardware 5.26, firmware 1.4.0 | TPAP | Tested, works |
| HS200 hardware 5.26, firmware 1.0.3 | KLAP | Tested, works |

The `protocol` attribute on each switch entity shows which one is in use.
Other hardware and firmware versions have not been tested.

## Requirements
- Home Assistant with the built-in Marketplace (2026.11 or newer; tested on 2026.12.0)
- A GitHub account, which the Marketplace needs for custom repositories
- The TP-Link account that owns the switches

## Install from the Marketplace
This bridge is a custom repository, so you add it by link.

1. Back up Home Assistant.
2. If you copied `kasa_tpap` into `custom_components` by hand before, the Marketplace install
   replaces those files.
3. Go to **Settings > Marketplace** and select **Add from link**.
4. Enter `YOUR_USERNAME/kasa-tpap-bridge` and select **Add**. If asked for a type, choose
   **Integration**.
5. If prompted, connect GitHub: select **Continue**, open the link, enter the code and approve.
6. Open **Kasa TPAP Bridge** from the list and install it.
7. Restart Home Assistant. It needs internet access to download any missing dependencies.

## Set up your switches
1. In the Kasa app, turn **Me > Settings > Third-Party Compatibility** off, then power cycle
   the switches.
2. In the TP-Link Smart Home integration, disable the entry for each switch you are moving, and
   ignore any new TP-Link discovery prompt for it.
3. Go to **Settings > Devices & services > Add integration** and select **Kasa TPAP Bridge**.
4. Enter the switch IP address and the TP-Link account email (case sensitive) and password.
5. Repeat for each switch.

Turning Third-Party Compatibility off may affect other TP-Link devices that rely on it. Check them
afterwards. Turn off auto-update on switches with older firmware if you want to choose when they
upgrade. Give each switch a fixed IP (DHCP reservation).

## Update
Install the update when the Marketplace offers it, then restart Home Assistant.

## Keep your automations
Delete or rename the old entity, then rename the new entity to the old entity ID.
Automations that use *device* triggers or actions must be re-selected.

## Login safety
If a switch rejects the login, the bridge stops trying and asks you to sign in again.
Do not retry repeatedly: the switch can lock out logins. Restarting Home Assistant makes one new attempt.

## Debug logging
    logger:
      logs:
        custom_components.kasa_tpap: debug
Check logs for personal data before sharing them.

## Remove
Delete the integration entries, remove Kasa TPAP Bridge in the Marketplace, restart Home
Assistant, and re-enable the TP-Link entries.

## License
The bundled library is GPL-3.0-or-later; see `custom_components/kasa_tpap/_kasa/LICENSE`.

## Credits
This bridge bundles a modified copy of [python-kasa](https://github.com/python-kasa/python-kasa).
TPAP support comes from [ZeliardM](https://github.com/ZeliardM)'s
[pull request #1592](https://github.com/python-kasa/python-kasa/pull/1592), commit `604f4bb`,
which had not been merged when this copy was taken. Thanks to ZeliardM and the python-kasa
contributors. This project is not affiliated with or endorsed by them, TP-Link or Home Assistant.
