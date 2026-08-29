# Team Project Planner API

A lightweight REST API for managing teams, users, and project boards. Built for simplicity and ease of testing with tools like Postman.

## What This Does

This is a Flask-based backend that helps you organize teams and track their work. Think of it as a simplified project management system where you can:

- Create and manage users
- Organize users into teams
- Create project boards for teams
- Add and track tasks on those boards
- Export board data when needed

The whole thing runs locally and stores data in simple JSON files, so you don't need to mess with databases or complicated setup.

## Why I Built It This Way

### Flask over FastAPI or Django

I went with **Flask** because this project is straightforward and doesn't need the overhead of Django's ORM or admin panel. Flask gives you just enough structure without forcing you into patterns you don't need. Plus, it's super easy to test REST endpoints with Postman or curl.

### JSON File Storage

You might be wondering—why no PostgreSQL or MongoDB? Here's the thing: this is a project meant for **testing and demonstration**. Using JSON files means:
- Zero setup time (no database installation or configuration)
- Easy to inspect what's stored (just open the files in `db/`)
- Portable—works anywhere Python runs
- Perfect for local development and testing

If this were going to production, I'd swap the `storage.py` module for SQLAlchemy or similar. But for now, JSON keeps things simple.

### Modular Architecture

I split the code into clear layers:

```
api/          # Business logic (UserAPI, TeamAPI, BoardAPI)
db/           # Data storage (JSON files)
app.py        # HTTP layer (Flask routes)
*_base.py     # Abstract base classes (interfaces)
```

This separation makes it easy to:
- Test business logic independently
- Swap out storage backends later
- Understand what each piece does

I could've put everything in one file, but trust me—when you need to update how teams work, you'll appreciate having `team.py` isolated from the HTTP stuff.

### Error Handling

Custom error classes (`ValidationError`, `NotFoundError`, etc.) make debugging much easier. When something goes wrong, you get a clear error message instead of cryptic HTTP 500s. The Flask error handlers catch these and return proper status codes:
- `400` for validation issues
- `404` for missing resources
- `409` for duplicates
- `403` for forbidden operations

### RESTful Design

I stuck to REST conventions:
- `POST` creates resources
- `GET` retrieves them
- `PUT` updates
- `DELETE` removes

URLs are resource-oriented (`/users/:id`, `/teams/:id/boards`), which makes the API predictable. If you've used any modern REST API, you'll feel right at home.

## Getting Started

### Prerequisites

Just Python 3.7+ and pip. That's it.

### Installation

```bash
# Clone or navigate to the project
cd project

# Install dependencies
pip install -r requirements.txt
```

### Running the Server

```bash
python app.py
```

The API will start on `http://localhost:5005`.

Visit `http://localhost:5005/` to see all available endpoints.

### Testing

Use Postman, curl, or any HTTP client. Here's a quick example:

```bash
# Create a user
curl -X POST http://localhost:5005/users \
  -H "Content-Type: application/json" \
  -d '{"name": "John Doe", "display_name": "johnd"}'

# List all users
curl http://localhost:5005/users

# Create a team
curl -X POST http://localhost:5005/teams \
  -H "Content-Type: application/json" \
  -d '{"name": "Engineering", "description": "Dev team", "admin": "user_id_here"}'
```

## Project Structure

```
project/
├── app.py                   # Flask app and HTTP routes
├── requirements.txt         # Python dependencies
├── api/                     # Business logic layer
│   ├── user.py             # User management
│   ├── team.py             # Team management
│   ├── board.py            # Board and task management
│   ├── storage.py          # JSON file storage
│   └── exceptions.py       # Custom error types
├── db/                      # Data storage (JSON files)
│   ├── users.json
│   ├── teams.json
│   ├── boards.json
│   └── tasks.json
└── *_base.py               # Abstract interfaces
```

## API Endpoints

All endpoints return JSON. Check `http://localhost:5005/` for the full list, or see the endpoint documentation in `app.py`.

**Users:**
- `POST /users` - Create user
- `GET /users` - List all users
- `GET /users/:id` - Get user details
- `PUT /users/:id` - Update user
- `GET /users/:id/teams` - Get user's teams

**Teams:**
- `POST /teams` - Create team
- `GET /teams` - List teams
- `GET /teams/:id` - Get team details
- `PUT /teams/:id` - Update team
- `POST /teams/:id/users` - Add users to team
- `DELETE /teams/:id/users` - Remove users from team
- `GET /teams/:id/users` - List team members

**Boards:**
- `POST /boards` - Create board
- `DELETE /boards/:id` - Close board
- `GET /boards/:id/export` - Export board
- `GET /teams/:id/boards` - List team boards

**Tasks:**
- `POST /tasks` - Add task to board
- `PUT /tasks/:id` - Update task status

## What I'd Change for Production

If this were a real production system, here's what I'd do differently:

1. **Database**: Swap JSON files for PostgreSQL or MongoDB
2. **Authentication**: Add JWT or OAuth for securing endpoints
3. **Validation**: Use something like Pydantic or Marshmallow for request validation
4. **Testing**: Add pytest unit and integration tests
5. **Deployment**: Containerize with Docker, add nginx, use Gunicorn
6. **Monitoring**: Add logging, error tracking (Sentry), and metrics

But for a local testing API? This setup is perfect.

## Thoughts and Reflections

Building this taught me that **simplicity is underrated**. I initially wanted to use SQLAlchemy and add authentication, but then I realized—who am I building this for? It's a testing tool, not a SaaS product.

Stripping it down to the essentials made the code cleaner and easier to debug. Sometimes the best architecture is the one that doesn't get in your way.

The modular design paid off too. When I needed to change how task statuses worked, I only touched `board.py`. The HTTP layer and storage didn't care. That's abstraction working as intended.

---

**Built with ☕ and Flask**
