#pragma once
// iOS 18.6 (experimental): a library of its own, built by ../ios17/build_compat.py from the same shims, with iOS 26 as the newer system.
// iOS 18 has much of what the library for iOS 17 adds (Tab, Synchronization, RangeSet, the split overlays of libswiftDarwin), and a type
// that is there twice breaks apps, so the library leaves all of that to the system. Only 18.6 has been built; others are refused.
static const char *const kProvided18[] = {"/usr/lib/EncoreApps16.dylib"};
static const ELSystem kSystem18 = {
    .major = 18, .oldestMinor = 6, .newestMinor = 6, .byMinor = true,
    .provided = kProvided18, .providedCount = sizeof kProvided18 / sizeof *kProvided18,
    // iOS 18's Swift, 6.0, reads the __swift60_hooks of an app itself: nothing is renamed.
    .runtimeHooks = "",
    .fromOriginals = true, .uikit = false, .packs = false, .arriveLate = true,
    .capabilities = ELCapLegacy,
};
