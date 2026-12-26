export const SITE = {
  name: 'Bloodtty',
  url: 'https://bloodtty.org',
  title: 'Bloodtty — Native terminal for macOS',
  description: 'A native terminal emulator for macOS, written in Blood.',
  github: 'https://github.com/zaghloulme/bloodtty',
  releases: 'https://github.com/zaghloulme/bloodtty/releases',
  releasesLatest: 'https://github.com/zaghloulme/bloodtty/releases/latest',
  discussions: 'https://github.com/zaghloulme/bloodtty/discussions',
  issues: 'https://github.com/zaghloulme/bloodtty/issues',
  securityAdvisories: 'https://github.com/zaghloulme/bloodtty/security/advisories/new',
  installScript: 'https://raw.githubusercontent.com/zaghloulme/bloodtty/main/scripts/install.sh',
  uninstallScript: 'https://raw.githubusercontent.com/zaghloulme/bloodtty/main/scripts/uninstall.sh',
  bloodUrl: 'https://github.com/anomalyco/blood',
  version: '1.0.3',
  currentRelease: '1.0.3',
  releaseDate: '2026-12-26',
  license: 'MIT',
} as const;

export const INSTALL_CMD = `curl -fsSL ${SITE.installScript} | bash`;
export const UNINSTALL_CMD = `curl -fsSL ${SITE.uninstallScript} | bash`;
export const BREW_CMD = 'brew install --cask zaghloulme/tap/bloodtty';
export const DMG_URL = `${SITE.releases}/download/v${SITE.version}/Bloodtty-${SITE.version}-macos-universal.dmg`;
export const ZIP_URL = `${SITE.releases}/download/v${SITE.version}/Bloodtty-${SITE.version}-macos-universal.zip`;

export const STATS = [
  { value: '193', label: 'config options', sub: 'recognized, validated & imported' },
  { value: '350', label: 'bundled themes', sub: '42 complete palettes in the gallery' },
  { value: '86', label: 'keybind actions', sub: 'configurable' },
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
  'Config import',
  'Live config reload',
  'AppKit + Metal',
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
        description: 'Prebuilt downloads, Homebrew cask and install script for macOS.',
      },
      {
        title: 'Build from Source',
        href: '/docs/install/build/',
        description: 'Toolchain, dependencies, and packaging commands for local builds.',
      },
      {
        title: 'Packaging',
        href: '/docs/install/packaging/',
        description: 'How the macOS app, DMG, ZIP, Sparkle appcast and Homebrew cask are produced.',
      },
      {
        title: 'Release Notes',
        href: '/docs/install/release-notes/',
        description: 'What is new in Bloodtty 1.0.3 and earlier releases.',
      },
    ],
  },
  {
    title: 'Configuration',
    items: [
      {
        title: 'Overview',
        href: '/docs/config/',
        description: 'TOML configuration, file locations, and live reload.',
      },
      {
        title: 'Option Reference',
        href: '/docs/config/reference/',
        description: 'All 193 configuration options with documentation.',
        badge: '193',
      },
      {
        title: 'Keybindings & Actions',
        href: '/docs/config/keybindings/',
        description: 'Default keybindings plus the full 86-action reference.',
        badge: '86',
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
        description: 'A drop-down terminal with a configurable edge, screen and global hotkey.',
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
        description: 'AppKit + Metal, vibrancy, Quick Terminal, AppleScript automation, Quick Look and updates.',
      },
      {
        title: 'Security',
        href: '/docs/features/security/',
        description: 'Clipboard policies, safe paste, secure input, and update verification.',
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
    version: '1.0.3',
    tag: 'v1.0.3',
    label: 'Current release',
    status: 'released',
    date: 'v1.0.3 · current',
    summary: 'Bloodtty 1.0.3 is a macOS-only release. The app, tooling, website and documentation now target macOS 15+ exclusively.',
    sections: [
      {
        title: 'Platform',
        items: [
          'Bloodtty is now built, signed, notarized and distributed for macOS only.',
          'The app ships as a universal binary for Apple Silicon and Intel, with AppKit and Metal.',
        ],
      },
      {
        title: 'Cleanup',
        items: [
          'Trimmed the app, website, README and repository to macOS-only content.',
          '193 config options and 86 actions remain.',
        ],
      },
      {
        title: 'Release and updates',
        items: [
          'Developer ID signed, hardened-runtime, notarized and stapled DMG and ZIP.',
          'Sparkle 2 automatic updates with an EdDSA-signed appcast.',
          'Homebrew cask and install script.',
        ],
      },
    ],
    links: [{ label: 'Download v1.0.3', href: '/download/' }],
  },
  {
    version: '1.0.3',
    tag: 'v1.0.3',
    label: 'macOS update',
    status: 'released',
    date: 'v1.0.3',
    summary: 'Bloodtty 1.0.3 fixed macOS build details and shipped signed, notarized builds with Sparkle 2 updates.',
    sections: [
      {
        title: 'macOS',
        items: [
          'Developer ID signing, Apple notarization, stapling and Sparkle 2 appcast.',
          'Homebrew cask and install script.',
        ],
      },
    ],
    links: [{ label: 'Download v1.0.3', href: `${SITE.releases}/tag/v1.0.3` }],
  },
  {
    version: '1.0.1',
    tag: 'v1.0.1',
    label: 'macOS update',
    status: 'released',
    date: 'v1.0.1',
    summary: 'Bloodtty 1.0.1 shipped signed and notarized macOS builds with Sparkle 2 automatic updates and a Homebrew cask.',
    sections: [
      {
        title: 'macOS',
        items: [
          'Developer ID signed, hardened-runtime, notarized and stapled DMG and ZIP.',
          'Sparkle 2 automatic updates and Homebrew cask.',
        ],
      },
    ],
    links: [{ label: 'Download v1.0.1', href: `${SITE.releases}/tag/v1.0.1` }],
  },
  {
    version: '1.0.0',
    tag: 'v1.0.0',
    label: '1.0 launch',
    status: 'released',
    date: 'v1.0.0',
    summary: 'Bloodtty 1.0: a native macOS terminal with tabs, splits, 350 bundled themes, shell integration and an embeddable terminal core.',
    sections: [
      {
        title: 'Performance & rendering',
        items: [
          'AppKit + Metal UI with multithreaded PTY workers, synchronized rendering and idle-efficient frame pacing.',
          'Headless PNG screenshots and deterministic demo modes for visual checks in CI.',
        ],
      },
      {
        title: 'macOS',
        items: [
          'Universal app for Apple Silicon and Intel: native menus, vibrancy/glass, IME, accessibility, notifications, Quick Terminal, AppleScript automation, Quick Look, window restore and Secure Keyboard Entry.',
          'DMG/zip, Homebrew cask and Sparkle 2 signed appcast update checks with a Settings toggle.',
        ],
      },
      {
        title: 'Terminal & workflow',
        items: [
          'Multiple windows, tabs, horizontal and vertical splits, resize/zoom/equalize, drag tab reordering, tab rename/color, and prompt titles.',
          'Shell integration for zsh, bash, fish, Nushell and Elvish, including CWD tracking, prompt marks and jumping, and resize-safe prompts.',
          'Kitty graphics, Kitty keyboard protocol, DEC 2026 synchronized output, OSC 8 hyperlinks, OSC 52 clipboard policy, truecolor, and Unicode grapheme handling.',
          'SSH wrapper: bloodtty +ssh with xterm-bloodtty terminfo, clipboard forwarding, environment forwarding, optional mux persistence, and a destination cache.',
        ],
      },
      {
        title: 'Customization',
        items: [
          'Configuration options accepted, validated, imported and hot-reloaded, with a comment-preserving Settings editor.',
          '350 bundled themes plus custom theme files and live light/dark switching.',
          'Command palette, right-click context menu, and the +list-themes / +list-keybinds / +list-actions / +validate-config tooling.',
        ],
      },
      {
        title: 'Security & embedding',
        items: [
          'No telemetry, analytics, or crash reporting.',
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
    summary: 'The first public Bloodtty build, written in Blood, with configuration, tabs, splits, themes, shell integration and SSH support.',
    sections: [
      {
        title: 'Highlights',
        items: [
          'Native macOS AppKit + Metal app.',
          'Tabs, resizable splits, command palette, settings modal, inspector drawer and right-click menu.',
          'Configuration, themes, keybindings and actions, plus TOML config with live reload.',
          'OSC 52 clipboard policy, Kitty graphics, shell integration, SSH terminfo wrapper, and + info commands.',
          'MIT licensed, public CI releases, SHA-256 checksums, and no telemetry.',
        ],
      },
    ],
    links: [{ label: 'GitHub release', href: `${SITE.releases}/tag/v0.1.0` }],
  },
];

export const MARKETING_PAGES = [
  { title: 'Home', href: '/', description: 'Bloodtty — a native terminal emulator for macOS.' },
  { title: 'Download', href: '/download/', description: 'Install Bloodtty on macOS 15+.' },
  { title: 'Features', href: '/features/', description: 'Everything inside Bloodtty: native rendering, splits, themes, protocols and SSH.' },
  { title: 'Themes Gallery', href: '/themes/', description: 'Preview every built-in Bloodtty color theme with real palettes.' },
  { title: 'Roadmap', href: '/roadmap/', description: 'What ships in Bloodtty 1.0 and what comes next.' },
  { title: 'Releases & Changelog', href: '/releases/', description: 'Bloodtty release notes for v1.0.3 and earlier releases.' },
  { title: 'Press Kit', href: '/press/', description: 'Logos, screenshots, boilerplate and brand guidelines.' },
  { title: 'Privacy', href: '/privacy/', description: 'No telemetry, no analytics, no cloud.' },
  { title: 'Code Signing', href: '/code-signing/', description: 'How Bloodtty release artifacts are signed and verified.' },
  { title: 'Security', href: '/security/', description: 'Report a vulnerability and verify your download.' },
];
