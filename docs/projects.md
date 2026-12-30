# Project guide

Start with a project's own README for current setup instructions, feature availability and limitations. This guide points visitors to the best entry point without duplicating version numbers or temporary build-artifact links.

| If you want to… | Start here | What to review |
| --- | --- | --- |
| Explore a browser workspace across desktop and phone | [Elsewhere repository](https://github.com/lk64665/elsewhere) · [published releases](https://github.com/lk64665/elsewhere/releases) | Desktop and Android support differ. Review the experimental-build and signing notes before installing. |
| Send a prepared PDF from a phone to a PC | [Cloud Printing repository](https://github.com/lk64665/cloud-printing) · [web app](https://cloud-printing-lb.vercel.app/) | Based on [printer.party](https://github.com/bemayr/printer.party) by Bernhard Mayr. Browser download works independently of the optional Windows receiver. Review printer and driver limitations for unattended printing. |
| Try a Windows visualizer | [AURA Wallpapers releases](https://github.com/lk64665/aura-releases/releases) | Read the release notes, platform requirements, and installer/portable differences. Lyrics depend on availability. |
| Review a mobile checkout concept | [ZipTap repository](https://github.com/lk64665/ziptap) | Explore the Expo app structure and production notes. Do not use prototype authentication or checkout for real payments. |
| Understand a scheduled media pipeline | [Shorts Studio repository](https://github.com/lk64665/shorts-studio) | Review the queue, duplicate detection, private visibility and publishing-rights requirements. The public repository is not a hosted dashboard login. |
| Explore backend service boundaries | [Aura Platform repository](https://github.com/lk64665/aura) | Review the AI assistant, credit scoring and GST reconciliation service structure. This is not the Windows visualizer. |

## Reviewing a project

- Follow the project's own setup instructions and check supported platforms.
- For downloads, prefer published release assets to temporary CI artifacts.
- Treat preview features and prototype integrations as experimental.
- Report project-specific bugs through that project's repository rather than through the profile repository.

[Back to the profile](../README.md)
