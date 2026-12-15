# Local configuration

Copy `bot/.env.example` to `bot/.env` and `admin_bot/.env.example` to `admin_bot/.env`. Fill the required values locally before starting either process. The example files intentionally contain no credentials.

The voice client reads **ELEVENLABS_KEY** through the existing settings class. Configure **BOT_TOKEN**, the bot name/channel, **DATABASE_USER**, **DATABASE_PASSWORD**, database host/port/name, and **REDIS_USER** / **REDIS_PASS** in the relevant local environment files.

Mutable proxy settings belong in `data/settings.json`, which is ignored by Git. The application creates an empty file automatically when it is missing; alternatively copy `data/settings.example.json` and configure it locally or through the admin interface. Never commit proxy usernames/passwords or provider keys.

Removing credentials from the current branch does not remove earlier commits. Replace previously exposed credentials through their providers before using them again.
