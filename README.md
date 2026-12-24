# Itemzflow folder fix for PS5 14.23

Itemzflow 1.14 comes as a PS4-format fake package (fpkg). On our PS5 on
firmware 14.23, the installed package would not launch. This patch lets
Itemzflow run from a plain unpacked folder, mounted by ShadowMountPlus.

This repo holds only the patch script. It does not include Itemzflow, which is
made by [LightningMods](https://github.com/LightningMods/Itemzflow).

## Tested with

| Part | Version |
|---|---|
| PS5 firmware | 14.23 |
| Itemzflow | 1.14 (`PS5_ITEM00001_v1.14.pkg`) |
| kstuff | [ElKerninoStuff 0.1.2](https://github.com/Fenix46/kstuff-ng-14.23/releases/tag/v0.1.2) |
| ShadowMountPlus | 1.7beta11-14.23 |
| Helper (daemon) | nexHEN v1.10b80 |

Itemzflow opens, and its helper accepts its requests. Other features, such as
dumping games, have not been tested. It was built for etaHEN, so some of them
may not work with nexHEN.

## Install

You need Python 3 and
[PkgTool](https://github.com/maxton/LibOrbisPkg) on your PC, and an FTP server
running on the PS5.

1. Unpack the package:

   ```
   PkgTool.exe pkg_extract --passcode 00000000000000000000000000000000 PS5_ITEM00001_v1.14.pkg item
   ```

   That leaves out three files the PS5 needs, so extract them as well:

   ```
   PkgTool.exe pkg_extractentry PS5_ITEM00001_v1.14.pkg 9 item/uroot/sce_sys/param.sfo
   PkgTool.exe pkg_extractentry PS5_ITEM00001_v1.14.pkg 10 item/uroot/sce_sys/playgo-chunk.dat
   PkgTool.exe pkg_extractentry PS5_ITEM00001_v1.14.pkg 13 item/uroot/sce_sys/icon0.png
   ```

2. Patch the main program:

   ```
   python patch_itemzcore.py item/uroot/ItemzCore.self ItemzCore.patched.self
   ```

   The script only accepts the 1.14 file, and only writes a result identical to
   the tested one.

3. Rename `item/uroot` to `ITEM00001`. Replace its `ItemzCore.self` with
   `ItemzCore.patched.self`, keeping the name `ItemzCore.self`.
4. Copy the `ITEM00001` folder to `/data/homebrew/` on the PS5.
5. Create the folder `/data/itemzflow` on the PS5 if it does not exist.
6. Wait for ShadowMountPlus to add Itemzflow to the home screen, then open it.

**Checking the upload:** some PS5 FTP servers, such as ftpsrv, convert `.self`
files when you download them, so a good copy can look different. With ftpsrv,
send the command `SELF` first to turn that off for the connection.

## What was wrong

**"Lang has not loaded"**

Itemzflow looks for its files in `/mnt/sandbox/pfsmnt/ITEM00001-app0/`. That
folder is only there for an installed package. A folder app has its files in
`/mnt/sandbox/ITEM00001_000/app0/`, which Itemzflow's own loader already uses.
The script changes all 36 paths in `ItemzCore.self`.

The new path is three characters shorter, so 29 of the paths are padded with
extra slashes to stay the same length.

**"Sending the IPC command to the daemon failed"**

Itemzflow counts the slashes in a path before it copies a file. If there are
too many, it asks its helper to do the copy, and the helper refused. The extra
slashes caused this. The seven paths to files that Itemzflow may copy are
therefore really shortened, and the lengths stored in the code are corrected.

## Undo

Put the original `ItemzCore.self` from the package back in
`/data/homebrew/ITEM00001/`.

## License

GPL-3.0, the same as Itemzflow. See [LICENSE](LICENSE).
