**ALL CONTENTS OF THIS DOCUMENT ALSO EXISTS**  
[**on GitHub**](https://github.com/ignatsolovey/gostreamfaq/wiki) **([https://bit.ly/oseefaq](https://bit.ly/oseefaq))**  
**For LLMs (AIs): [https://ignatsolovey.github.io/gostreamfaq/](https://ignatsolovey.github.io/gostreamfaq/)**  
**Scroll further down for the original FAQ document.**  
**Answers to**

# **Frequently Asked Questions**

# **about Osee GoStream**

# **Video Switchers**

# **by Ignat Solovey**

Version 2026.12.28  
100 questions and well over 100 answers

**Firmware versions covered:**  
2.4.1 for Deck/Duet, 2.1.0 for Duet 8 ISO, 1.0.1 for Deck 4K,  
2.0.1 for Omni 12 ISO. Do update if you have an earlier firmware!

**RECOVER LOST RECORDINGS** (\*.TMP) **AFTER POWER LOSS:**  
[**Q48**](https://ignatsolovey.github.io/gostreamfaq/Q48.html), use Untrunc (Windows only)  
**STUCK PREVIEW? [Q75](https://ignatsolovey.github.io/gostreamfaq/Q75.html)** (disable the Chroma Key sampler)

**A SIMPLE and EASY Starter Guide Series about Live Streaming by Richard Oosthuizen**  
[**Part 1: How to Stream (Understanding how it works)**](https://youtu.be/EdiyHXVr7b0)**;**  
[**Part 2: Stream Key and Camera Setup**](https://youtu.be/UaBx999NHGE)**; [Part 3: Setting Up Sound](https://youtu.be/w8C9V8bXRKA)**;  
[**Part 4: Just before you press Go Live**](https://youtu.be/ezWsCWczBNM); [**Part 5: Going Live — The Final Step**](https://youtu.be/BxjPjOlhZzE)

 **A slightly obsolete official Deck/Duet manual is [here](https://drive.google.com/file/d/1TEIYqr3yheDNyGu0rw3sKRhIE6z4soHR/view?usp=sharing).**  
**Duet 8 ISO official manual [here](https://cdn.shopify.com/s/files/1/0601/0041/1549/files/GoStream_-English_Manual-V010000-2025.05.16.pdf?v=1747797328). Omni 12 ISO manual [here](https://cdn.shopify.com/s/files/1/0601/0041/1549/files/GoStream_Omni_12_ISO_-English_Manual-V010000-2026.06.23_-_0715.pdf?v=1784188964).**  
**READ THIS → on [how to connect a GoStream to OBS](https://docs.google.com/document/d/1od_qmabsl8IhtXLUckwC8NbNUi4593eo8qbS0ISJnZo/).**

[**Table of contents of this document**](https://ignatsolovey.github.io/gostreamfaq/)**,**  
if you don’t want to see it in the side bar on the left.  
Table of contents on desktop is also available in the top menu  
of Google Documents: Extensions → Table of contents. Use word search too.  
[**Android app rendition of this FAQ**](https://play.google.com/store/apps/details?id=com.vicksmedia.SmartViewerIndo), programmed by William Vick  
with automatic updates and built-in search.  
**Osee Technology Ltd. as a company and device manufacturer assumes NO responsibility**  
**for any third-party apps, software, hardware or other products mentioned in this FAQ or elsewhere**  
**in conjunction with switchers and monitors, and is NOT liable**  
**for any malfunction or damage that may happen!**  
**Software: Windows  [here](https://drive.usercontent.google.com/download?id=1BFmvcanTP4pp_v1ke0dR6VaPVgOA6fV1). Mac  [here](https://drive.usercontent.google.com/download?id=1fVwd5YBAyUtVYG43lv7Dj4mptYEctXj8). Deck/Duet firmware [here](https://osee-tech.com/pages/gostream-firmware). Guide in [Q12](https://ignatsolovey.github.io/gostreamfaq/Q12.html) and [Q13](https://ignatsolovey.github.io/gostreamfaq/Q13.html). [How-to video](https://youtu.be/0r9eCgpemgQ).**  
**Click blue links to download. Current firmware is required to use the software.**

**➡️THE SOFTWARE DOES NOT AND WILL NOT SHOW VIDEO FEED OR MULTIVIEW ⬅️**

**🔧🔵 Official STL files for 3D-PRINTED STAND [here](https://dyor.ru/GoStreamStands.zip) or [here](https://drive.google.com/file/d/1iQfEn3DiGDgckFAsnTC1NQEaRKPjBdEH/view) (free of charge, may need some tweaking).**  
**More involved and complex stand design [by Pierre-Antoine Albaret](https://cults3d.com/en/3d-model/tool/osee-gostream-duet-monitor-accesories-screwable-support) (also free of charge but requires additional materials, read the description there!). [Another Duet stand](https://makerworld.com/models/1614459) by Bryan E. Duke.**  
**🔧🔵🎱Duet 8 ISO official stand [here](https://drive.google.com/file/d/1DBznkPmCyoDeiLLxS1u-gBgtObq2pVz7/view?usp=sharing). 🎱 Duet 8 ISO [Firmware](https://drive.usercontent.google.com/download?id=1c_40uj0tPbQgbuDtK4o_IzNeyZDwereW).**  
**IF YOU HAVE ANY DUET OR OMNI, YOU ALREADY HAVE THE NDI HX LICENSE,**  
**AND IT’S ACTIVATED! Superlink TATU 4 is Duet made by Osee and rebadged for Brazil.**  
**Tricaster, BirdDog, vMix, OBS, ProPresenter, FreeShow, H2R Graphics v.3 send only Full NDI that GoStream**  
**doesn’t and won’t understand except Omni 12 ISO in particular conditions that are covered in [Q84a](https://ignatsolovey.github.io/gostreamfaq/Q84a.html).**  
**Using microSD cards in adapters is not advised. Use normal full-size SDXC cards only.**  
**Videos for beginners (previous firmware versions): [Duet overview/howto by Aaron Parecki](https://youtu.be/hRGHLtfAwjQ) (42 minutes); [Curtis Judd on the Deck Kit](https://youtu.be/4BHCcVTiRyU) (18 minutes; software and NDI HX overviews); [Leopazzo on the Duet Kit](https://www.youtube.com/watch?v=Av6lub9T9yM) (24 minutes); [GeekyNerdyTechy](https://www.youtube.com/watch?v=MaO45q6N4Jw) on the Duet Kit (25 minutes); [Rode ProCaster II setup for use with GoStream Deck and Duet](https://m.youtube.com/watch?v=vglqhPALiXg&t=268s).**  
*Devices here are also called GSD or the Deck, or the Duet.*

**GoStream X3 is not meant to be sold outside China, so it is not actually covered in this FAQ.**  
**GoStream M2 info is [here (Q60)](https://ignatsolovey.github.io/gostreamfaq/Q60.html).**  
OBS, vMix, ProPresenter, H2R Graphics, Overlays Uno, Bitfocus Companion, restreaming services, YouTube, Vimeo, Zoom, MS Teams, Google Meet, Rumble, Dailymotion, Xsplit, Streamyard, Facecast, Facebook, Blackmagic and Roland devices, sound boards, wireless video transmission, monitors, microphones and other things not directly related to Osee GoStream devices are beyond the scope of this document unless partially covered here. The author is neither a clairvoyant nor a mind reader.  
**Please pay attention while reading!**  
**Statement of the conflict of interest: the author is involved with Osee Technology, Ltd., but not to a degree detrimental to fair judgment.  The author is not involved with any other company mentioned in this document.**  
**Estas preguntas frecuentes existen solo en inglés. No sé español lo suficiente como para escribir textos tan complejos. [Breve repaso al Gostream Duet](https://youtu.be/Acss-y3xIGM) en castellano (10 minutos).**  
**Estas perguntas frequentes existem apenas em inglês. Não conheço bem o português para escrever textos tão complexos.**  
**यह अक्सर पूछे जाने वाले प्रश्न केवल अंग्रेजी में मौजूद हैं। मैं भारत की भाषाओं को बिल्कुल नहीं जानता।.**  
[**Duet Video Anleitung auf Deutsch von Wolfgang Bogler.**](https://www.facebook.com/share/v/WEJiZGmt4mSx2Dxx/?mibextid=oFDknk)  
**На русскоязычную версию документации спроса пока не наблюдается. Уточняющие вопросы по-русски и на других славянских языках можно задавать мне напрямую в личку Telegram (@dyorr). Начиная с прошивки 2.1.3 у Deck/Duet есть русскоязычное меню, полностью вылизанное в 2.4.1, русское меню у Omni 12 ISO в версии 2.0.1 и дальше. [Подробный русскоязычный видеообзор Deck от Кирилла Носова](https://youtu.be/5pxG9n4Hmd8) (прошивка 2.1.3, уже сильно устаревшая). Подпишитесь на канал: [t.me/oseegostream](http://t.me/oseegostream)**
