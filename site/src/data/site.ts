export const SITE = {
  name: 'Bloodtty',
  url: 'https://bloodtty.org',
  title: 'Bloodtty — Native terminal for macOS and Linux',
  description:
    'A fast, native, GPU-accelerated terminal emulator written in Blood. AppKit + Metal on macOS; Wayland, X11 and Vulkan on Linux.',
  github: 'https://github.com/zaghloulme/bloodtty',
  releases: 'https://github.com/zaghloulme/bloodtty/releases',
  releasesLatest: 'https://github.com/zaghloulme/bloodtty/releases/latest',
  discussions: 'https://github.com/zaghloulme/bloodtty/discussions',
  issues: 'https://github.com/zaghloulme/bloodtty/issues',
  securityAdvisories: 'https://github.com/zaghloulme/bloodtty/security/advisories/new',
  installScript: 'https://raw.githubusercontent.com/zaghloulme/bloodtty/main/scripts/install.sh',
  uninstallScript: 'https://raw.githubusercontent.com/zaghloulme/bloodtty/main/scripts/uninstall.sh',
  bloodUrl: 'https://github.com/anomalyco/blood',
  version: '1.0.2',
  currentRelease: '1.0.2',
  releaseDate: '2026-12-25',
  license: 'MIT',
} as const;

export const INSTALL_CMD = `curl -fsSL ${SITE.installScript} | bash`;
export const UNINSTALL_CMD = `curl -fsSL ${SITE.uninstallScript} | bash`;
export const APT_KEY_CMD =
  'sudo install -d -m 0755 /usr/share/keyrings && curl -fsSL https://apt.bloodtty.org/bloodtty-archive-keyring.gpg | sudo tee /usr/share/keyrings/bloodtty.gpg > /dev/null';
export const APT_REPO_LINE =
  'deb [signed-by=/usr/share/keyrings/bloodtty.gpg] https://apt.bloodtty.org stable main';
export const APT_REPO_CMD = `echo '${APT_REPO_LINE}' | sudo tee /etc/apt/sources.list.d/bloodtty.list`;
export const APT_INSTALL_CMD = 'sudo apt update && sudo apt install bloodtty';
export const BREW_CMD = 'brew install --cask zaghloulme/tap/bloodtty';
export const DMG_URL = `${SITE.releases}/download/v${SITE.version}/Bloodtty-${SITE.version}-macos-universal.dmg`;
export const ZIP_URL = `${SITE.releases}/download/v${SITE.version}/Bloodtty-${SITE.version}-macos-universal.zip`;
export const APPIMAGE_URL = `${SITE.releases}/download/v${SITE.version}/Bloodtty-${SITE.version}-x86_64.AppImage`;

export const STATS = [
  { value: '211', label: 'config options', sub: 'recognized, validated & imported' },
  { value: '350', label: 'bundled themes', sub: '42 complete palettes in the gallery' },
  { value: '88', label: 'keybind actions', sub: 'compatible' },
  { value: '0', label: 'telemetry', sub: 'no analytics, no cloud' },
] as const;

export const CAPABILITIES = [
  'Truecolor & styled underlines',
  'Tabs & resizable splits',
  'Kitty graphics',
  'Kitty keyboard protocol',
  'DEC 2026 synchronized output',
  'OSC 8 hyperlinks',
  'OSC 52 clipboard policy',
  'Shell integration',
  'SSH terminfo wrapper',
  'Command palette',
  'Quick Terminal',
  'Embedding library',
  'config import',
  'Live config reload',
  'Metal on macOS',
  'wgpu / Vulkan on Linux',
] as const;

export const NAV_LINKS = [
  { title: 'Features', href: '/features/' },
  { title: 'Themes', href: '/themes/' },
  { title: 'Docs', href: '/docs/' },
  { title: 'Releases', href: '/releases/' },
] as const;

export type DocItem = {
  title: string;
  href: string;
  description: string;
  badge?: string;
};

export type DocSection = {
  title: string;
  items: DocItem[];
};

export const DOCS_NAV: DocSection[] = [
  {
    title: 'About',
    items: [
      {
        title: 'About Bloodtty',
        href: '/docs/about/',
        description: 'What Bloodtty is, how it is built, and the principles behind it.',
      },
    ],
  },
  {
    title: 'Install',
    items: [
      {
        title: 'Binaries & Packages',
        href: '/docs/install/',
        description: 'Prebuilt downloads and package managers for macOS and Linux.',
      },
      {
        title: 'Build from Source',
        href: '/docs/install/build/',
        description: 'Toolchain, dependencies, and packaging commands for local builds.',
      },
      {
        title: 'Packaging',
        href: '/docs/install/packaging/',
        description: 'How release artifacts, repositories, and signatures are produced.',
      },
      {
        title: 'Release Notes',
        href: '/docs/install/release-notes/',
        description: 'What is new in Bloodtty 1.0.2, 1.0.1, 1.0.0 and the initial 0.1.0 release.',
      },
    ],
  },
  {
    title: 'Configuration',
    items: [
      {
        title: 'Overview',
        href: '/docs/config/',
        description: 'TOML configuration, file locations, configuration compatibility, and live reload.',
      },
      {
        title: 'Option Reference',
        href: '/docs/config/reference/',
        description: 'All 211 compatible configuration options with upstream docs.',
        badge: '211',
      },
      {
        title: 'Keybindings & Actions',
        href: '/docs/config/keybindings/',
        description: 'Default macOS and Linux keymaps plus the full 88-action reference.',
        badge: '88',
      },
      {
        title: 'Themes',
        href: '/docs/config/themes/',
        description: 'Built-in palettes, light/dark pairing, and custom theme files.',
      },
    ],
  },
  {
    title: 'Features',
    items: [
      {
        title: 'Splits & Tabs',
        href: '/docs/features/splits/',
        description: 'Windows, tabs, panes, focus, zoom, and session behavior.',
      },
      {
        title: 'Shell Integration',
        href: '/docs/features/shell-integration/',
        description: 'Prompt marks, CWD tracking, and setup for zsh, bash, fish, Nushell, and Elvish.',
      },
      {
        title: 'Quick Terminal',
        href: '/docs/features/quick-terminal/',
        description: 'A drop-down terminal with a global hotkey on macOS; X11 global hotkeys and an in-app Toggle Quick Terminal action on Linux.',
      },
      {
        title: 'Modern Protocols',
        href: '/docs/features/protocols/',
        description: 'Kitty graphics, Kitty keyboard, OSC 8, OSC 52, synchronized output, and more.',
      },
      {
        title: 'SSH',
        href: '/docs/features/ssh/',
        description: 'The bloodtty +ssh terminfo wrapper, environment forwarding, and mux persistence.',
      },
      {
        title: 'macOS Features',
        href: '/docs/features/macos/',
        description: 'AppKit + Metal, vibrancy, Quick Terminal, AppleScript automation, Quick Look and signed update checks.',
      },
      {
        title: 'Security',
        href: '/docs/features/security/',
        description: 'Clipboard policies, safe paste, secure input, and update verification.',
      },
    ],
  },
  {
    title: 'Linux',
    items: [
      {
        title: 'Wayland & X11',
        href: '/docs/linux/',
        description: 'Vulkan requirements, compositor notes, packaging, and display-server behavior.',
      },
    ],
  },
  {
    title: 'Terminal API (VT) & Embedding',
    items: [
      {
        title: 'Terminal API (VT)',
        href: '/docs/vt/',
        description: 'VT emulation support, control sequences, and debugging tools.',
      },
      {
        title: 'Embedding Library',
        href: '/docs/embedding/',
        description: 'Embed the Bloodtty terminal and session engine in your own app.',
      },
    ],
  },
  {
    title: 'Help',
    items: [
      {
        title: 'Troubleshooting',
        href: '/docs/troubleshooting/',
        description: 'Fixes for launch, rendering, config, shell integration, and SSH issues.',
      },
    ],
  },
];

export const DOCS_FLAT: DocItem[] = DOCS_NAV.flatMap((section) => section.items);

export function normalizePath(pathname: string): string {
  if (!pathname) return '/';
  const clean = pathname.split(/[?#]/)[0];
  return clean.endsWith('/') ? clean : `${clean}/`;
}

export function getDocNeighbors(pathname: string): { prev: DocItem | null; next: DocItem | null } {
  const path = normalizePath(pathname);
  const idx = DOCS_FLAT.findIndex((item) => normalizePath(item.href) === path);
  if (idx === -1) return { prev: null, next: null };
  return {
    prev: idx > 0 ? DOCS_FLAT[idx - 1] : null,
    next: idx < DOCS_FLAT.length - 1 ? DOCS_FLAT[idx + 1] : null,
  };
}

export type ReleaseSection = {
  title: string;
  items: string[];
};

export type Release = {
  version: string;
  tag: string;
  label: string;
  status: 'released';
  date: string;
  summary: string;
  sections: ReleaseSection[];
  links?: { label: string; href: string }[];
};

export const RELEASES: Release[] = [
  {
    version: '1.0.2',
    tag: 'v1.0.2',
    label: 'Current release',
    status: 'released',
    date: 'v1.0.2 · current',
    summary:
      'Bloodtty 1.0.2 adds a Wayland layer-shell Quick Terminal, XDG Desktop Portal global shortcuts, Linux AT-SPI2 accessibility, an automatic software-Vulkan fast path with 30 fps pacing, and a HarfBuzz shaping cache.',
    sections: [
      {
        title: 'Linux performance',
        items: [
          'Software Vulkan (lavapipe/llvmpipe) automatically switches to a lightweight 30 fps path that skips dither, shadows, glass lighting and other expensive effects; hardware Vulkan keeps full quality.',
          'Added a HarfBuzz shaping cache and preferred high-performance Vulkan adapters; fixed macOS build target gating for the Linux software-renderer probe.',
        ],
      },
      {
        title: 'Wayland Quick Terminal',
        items: [
          '<code>zwlr_layer_shell_v1</code> Quick Terminal overlay (top layer, anchored top, keyboard-exclusive, full-width when spanning the output) with xdg-shell fallback.',
          'Wayland global hotkeys through XDG Desktop Portal GlobalShortcuts where available; X11 <code>quick_terminal_hotkey</code> remains supported.',
        ],
      },
      {
        title: 'Linux accessibility',
        items: [
          'Enabled AT-SPI2 over D-Bus: accessible tree, roles, states, actions, text, focus, announcements and cache registration for screen readers such as Orca.',
          'Accessibility D-Bus fd integrated into Wayland and X11 poll loops with automatic fallback when no accessibility bus is present.',
        ],
      },
      {
        title: 'Docs and copy',
        items: [
          'Cleaned public copy and stale links while preserving legal notices in <code>THIRD_PARTY_NOTICES.md</code> and <code>licenses/</code>.',
          'Corrected version facts, regenerated config option/action docs, and refreshed the press kit.',
        ],
      },
    ],
    links: [{ label: 'Download v1.0.2', href: '/download/' }],
  },
  {
    version: '1.0.1',
    tag: 'v1.0.1',
    label: 'Performance update',
    status: 'released',
    date: 'v1.0.1',
    summary:
      'Bloodtty 1.0.1 fixes Linux UI responsiveness by removing blocking desktop theme probes, prefers high-performance Vulkan adapters, and adds a clear software-Vulkan warning. macOS builds are signed, notarized and use Sparkle 2 automatic updates.',
    sections: [
      {
        title: 'Linux performance',
        items: [
          'Removed periodic <code>gsettings</code>/<code>gdbus</code> theme polling that spawned subprocesses on the UI thread; Linux now reads GTK settings directly.',
          'Vulkan adapter selection prefers high-performance adapters and warns when only a CPU/software Vulkan device (lavapipe/llvmpipe) is available.',
          'Set <code>BLOODTTY_GPU_INFO=1</code> to log the selected Vulkan adapter, and <code>BLOODTTY_SYSTEM_APPEARANCE=dark|light</code> to set system appearance without probing.',
        ],
      },
      {
        title: 'Release and packaging',
        items: [
          'Release builds compile with <code>--opt=3 --lto=full</code> on macOS and Linux.',
          'macOS: Developer ID signed, hardened-runtime, notarized, stapled DMG/ZIP with Sparkle 2 automatic updates and a Homebrew cask.',
          'Linux: persistent top bar, X11 global Quick Terminal hotkey, clipboard file/PNG transfer and native file dialogs.',
        ],
      },
    ],
    links: [{ label: 'Download v1.0.1', href: '/download/' }],
  },
  {
    version: '1.0.0',
    tag: 'v1.0.0',
    label: '1.0 launch',
    status: 'released',
    date: 'v1.0.0',
    summary:
      'Bloodtty 1.0: modern terminal behavior with native macOS and Linux apps, 350 bundled themes, a full 1.0 distribution, and a documented embedding surface.',
    sections: [
      {
        title: 'Performance & rendering',
        items: [
          'AppKit + Metal UI on macOS; Wayland/X11 + wgpu/Vulkan with FreeType, HarfBuzz and Fontconfig on Linux.',
          'Multithreaded PTY workers, synchronized rendering, and idle-efficient frame pacing that sleeps until input or PTY output arrives.',
          'Headless PNG screenshots and deterministic demo modes for visual checks in CI.',
        ],
      },
      {
        title: 'Native platforms',
        items: [
          'macOS 15+ universal app for Apple Silicon and Intel: native menus, vibrancy/glass, IME, accessibility, notifications, Quick Terminal, AppleScript automation, Quick Look, window restore and Secure Keyboard Entry.',
          'Linux x86_64: custom titlebar and tabs, XDG open/reveal, D-Bus notifications, fractional scaling, X11/Wayland text input, and an in-app Toggle Quick Terminal action.',
          'Distribution: macOS DMG/zip, Homebrew cask and Sparkle 2-compatible signed appcast update checks with a Settings toggle; signed apt repository, AppImage, Flatpak (Flathub), RPM/COPR and AUR packages on Linux.',
        ],
      },
      {
        title: 'Terminal & workflow',
        items: [
          'Multiple windows, tabs, horizontal and vertical splits, resize/zoom/equalize, drag tab reordering, tab rename/color, and prompt titles.',
          'Shell integration for zsh, bash, fish, Nushell and Elvish, including CWD tracking, prompt marks and jumping, and resize-safe prompts.',
          'Modern protocols: Kitty graphics, Kitty keyboard protocol, DEC 2026 synchronized output, OSC 8 hyperlinks, OSC 52 clipboard policy, truecolor, and Unicode grapheme handling.',
          'SSH wrapper: bloodtty +ssh with xterm-bloodtty terminfo, clipboard forwarding, environment forwarding, optional mux persistence, and a destination cache.',
        ],
      },
      {
        title: 'Customization & compatibility',
        items: [
          '211 configuration options accepted, validated, imported and hot-reloaded, with a comment-preserving Settings editor.',
          '350 bundled themes plus custom theme files, live light/dark switching, and a live preview gallery with 42 complete palettes.',
          '88 compatible actions, default macOS and Linux keymaps, command palette, right-click context menu, and the +list-themes / +list-keybinds / +list-actions / +validate-config tooling.',
        ],
      },
      {
        title: 'Security & embedding',
        items: [
          'No telemetry, analytics, or crash reporting. macOS updates check a Sparkle 2-compatible signed appcast and can be disabled in Settings.',
          'Safe paste, password-prompt detection, clipboard read/write policies, Secure Keyboard Entry, and signed release metadata.',
          'Embeddable terminal/session library and C ABI documented under embed/.',
        ],
      },
    ],
    links: [{ label: 'Download v1.0.0', href: '/download/' }],
  },
  {
    version: '0.1.0',
    tag: 'v0.1.0',
    label: 'Initial public release',
    status: 'released',
    date: 'December 24, 2026',
    summary:
      'The first public Bloodtty build: a native macOS and Linux terminal written in Blood, with compatible configuration, tabs, splits, themes, shell integration and SSH support.',
    sections: [
      {
        title: 'Highlights',
        items: [
          'Native macOS AppKit + Metal app and Linux Wayland/X11 + Vulkan build.',
          'Tabs, resizable splits, command palette, settings modal, inspector drawer and right-click menu.',
          'Compatible configuration, themes, keybindings and actions, plus TOML config with live reload.',
          'OSC 52 clipboard policy, Kitty graphics, shell integration, SSH terminfo wrapper, and + info commands.',
          'MIT licensed, public CI releases, SHA-256 checksums, and no telemetry.',
        ],
      },
    ],
    links: [{ label: 'GitHub release', href: `${SITE.releases}/tag/v0.1.0` }],
  },
];

export const MARKETING_PAGES = [
  { title: 'Home', href: '/', description: 'Bloodtty — a fast, native, GPU-accelerated terminal with a pulse.' },
  { title: 'Download', href: '/download/', description: 'Install Bloodtty on macOS and Linux.' },
  { title: 'Features', href: '/features/', description: 'Everything inside Bloodtty: native rendering, splits, themes, protocols and SSH.' },
  { title: 'Themes Gallery', href: '/themes/', description: 'Preview every built-in Bloodtty color theme with real palettes.' },
  { title: 'Roadmap', href: '/roadmap/', description: 'What ships in Bloodtty 1.0 and what comes next.' },
  { title: 'Releases & Changelog', href: '/releases/', description: 'Bloodtty release notes for v1.0.2, v1.0.1, v1.0.0 and v0.1.0.' },
  { title: 'Press Kit', href: '/press/', description: 'Logos, screenshots, colors, boilerplate and brand guidelines.' },
  { title: 'Privacy', href: '/privacy/', description: 'No telemetry, no analytics, no cloud.' },
  { title: 'Code Signing', href: '/code-signing/', description: 'How Bloodtty release artifacts are signed and verified.' },
  { title: 'Security', href: '/security/', description: 'Report a vulnerability and verify your download.' },
];
