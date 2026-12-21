# Cease Blame Counter

A small web service for Twitch chat bots.  
One shared global counter + per-channel custom messages.

## Public page

Visiting `/` shows a nice page:

> Cease has been blamed **(count)** times, and every single one of them is valid.

## Endpoints

| URL | Who can use it | Description |
|-----|----------------|-------------|
| `GET /` | Anyone | Public counter page |
| `GET /count?channel=NAME` | Bots / anyone | Increment global counter and return channel message |
| `GET /login` | You | Log in to the admin dashboard |
| `GET /admin` | Logged in only | Dashboard to edit messages and set the counter |
| `POST /setmessage` | Logged in only | Save/update a channel message |
| `POST /deletemessage` | Logged in only | Delete a channel message |
| `POST /setcount` | Logged in only | Set the global counter to a specific number |
| `GET /view` | Anyone | Plain-text summary |

Default admin password: `Flabbergastic42!`  
(Change it by setting the `ADMIN_PASSWORD` environment variable.)

## Local run

```bash
cd twitch-counter
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python app.py
```

Open http://localhost:5000

## Bot command example

```
!addcom !blame $(urlfetch https://YOUR-URL/count?channel=$(channel))
```

## Notes

- The public page and `/count` are open. Only the dashboard and message-editing endpoints require the password.
- Channel names are sanitized.
- Keep bot response messages under ~390 characters for Nightbot.
