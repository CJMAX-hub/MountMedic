# MountMedic
<img width="1590" height="1165" alt="image" src="https://github.com/user-attachments/assets/087726e6-d2a7-4faf-ba46-30d64b2791e6" />

A lightweight GTK3 GUI tool for Linux to easily manage, mount, and repair stubborn drives. 

Built specifically to solve the frustrating "dirty bit" and hibernation lockouts caused by the strict `ntfs3` kernel driver on modern Arch-based distributions (like CachyOS, EndeavourOS, and Arch Linux).

##  The Problem This Solves
If you dual-boot Windows, use shared external drives, or your computer crashed, you have probably seen this generic, unhelpful error when trying to click on your drive in Linux:

> `Error mounting /dev/sdX: wrong fs type, bad option, bad superblock... missing codepage or helper program`

Modern Linux kernels use a built-in driver called `ntfs3`. It is incredibly fast but **highly strict**. If a drive wasn't safely removed, or if Windows Fast Startup left it in a hibernated state, `ntfs3` detects a "dirty" state and completely locks you out to prevent data corruption. 

**MountMedic** gives you a simple GUI to bypass these lockouts, clear the filesystem warning flags, and safely mount your drives without dropping into the terminal.

##  Features
* **Status Indicators:** Instantly see which drives are 🟢 Mounted or ⚪ Unmounted.
* **Force Mount (ntfs-3g):** Bypasses the strict `ntfs3` kernel driver and forces the drive to mount using the forgiving `ntfs-3g` fallback.
* **Clear Dirty Bit:** A dedicated button to run `ntfsfix -d` and wipe the hidden warning flag that locks you out of your drive.
* **Remove Windows Hibernation:** Safely deletes the Windows hibernation file (`hiberfil.sys`) so Linux can mount the drive with Read/Write access.
* **Standard FS Repair:** Runs standard `fsck` or `ntfsfix` for general filesystem errors.
* **Polkit Integration:** Runs safely as a standard user, only prompting for your password (`pkexec`) for the exact commands that require root privileges.

##  Prerequisites
Make sure you have the necessary helper programs installed. On Arch/CachyOS, run:
`sudo pacman -S ntfs-3g exfatprogs dosfstools polkit`
*(Python 3 and GTK3 are also required, but are almost certainly already installed on your system).*

##  Installation (One-Click Setup)
1. Download the latest **MountMedic-Release.zip** from the [Releases](../../releases) page.
2. Extract the ZIP file to a folder.
3. Open your terminal inside that extracted folder and run the installer:
   `./install.sh`
4. You can now search for **MountMedic** in your system's Application Launcher!

*(The installer cleanly places the app in `/opt/MountMedic/` and creates a `.desktop` shortcut for you).*

## 🛠️ Recommended Fix Order for Locked Drives
If your drive refuses to mount, try these steps in order from least to most aggressive:
1. **Force Mount (ntfs-3g):** Often, just mounting it with the legacy driver and unmounting it fixes the internal state automatically.
2. **Clear Dirty Bit (NTFS):** Wipes the flag that makes the `ntfs3` driver panic.
3. **Repair FS:** Runs a standard filesystem check and repair.
4. **Remove Hibernation:** *Only use this if you cannot boot into Windows to perform a proper shutdown.* This will delete any unsaved Windows session data on that specific drive.
