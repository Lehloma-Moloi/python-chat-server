# Multi-Threaded Chat Server & Custom Network Protocol

## Overview
A hybrid TCP/UDP chat application developed in Python. This project utilizes raw sockets to facilitate real-time group messaging, private direct messages, and peer-to-peer media transfers. 

*Note: This was built as a collaborative university architecture project. My specific contributions are detailed below.*

## Architecture & Implementation
* **Hybrid Socket Design:** Implemented a dual-protocol system utilizing TCP (`SOCK_STREAM`) for reliable text communication and UDP (`SOCK_DGRAM`) for high-speed media streaming.
* **Concurrency:** Utilized a multi-threaded server architecture (`threading.Thread`) with thread-safe resource locks (`threading.Lock()`) to handle simultaneous client connections.
* **Database Persistence:** Integrated an SQLite database to store user credentials, track group memberships, and cache offline "voicemail" messages.
* **System Visualization:** Refer to `Untitled Diagram.png` in the repository for the complete architecture and data flow map.

## My Contributions
* **Core Application Logic:** Co-developed the primary socket logic and multi-threaded architecture, ensuring smooth concurrent execution of TCP and UDP connections without thread-locking.
* **Database Optimization:** Refactored and optimized the SQLite execution queries to ensure efficient handling of offline message caching and user retrieval during high-traffic server loads.

## Key Engineering Concepts
* Network Programming (TCP/IP & UDP)
* Thread pooling and concurrency locks
* SQLite database optimization
