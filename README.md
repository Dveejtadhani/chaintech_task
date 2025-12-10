





```

The API will be available at `http://localhost:8000/`

## API Documentation

### Authentication

#### Obtain JWT Token
```
POST /api/token/
Body: {
  "username": "your_username",
  "password": "your_password"
}
Response: {
  "access": "token...",
  "refresh": "token..."
}
```

#### Refresh Token
```
POST /api/token/refresh/
Body: {
  "refresh": "refresh_token"
}
```

### Event Endpoints

#### Create Event
```
POST /api/events/
Headers: Authorization: Bearer <access_token>
Body: {
  "title": "Event Title",
  "description": "Event description",
  "location": "Event location",
  "start_time": "2024-12-20T10:00:00Z",
  "end_time": "2024-12-20T12:00:00Z",
  "is_public": true
}
```

#### List Events (Paginated)
```
GET /api/events/
Query Parameters:
  - page: Page number
  - search: Search by title, description, location, organizer username
  - title: Filter by title (contains)
  - location: Filter by location (contains)
  - organizer__username: Filter by organizer username (contains)
  - is_public: Filter by public/private (true/false)
  - start_time__gte: Events starting from date
  - start_time__lte: Events ending before date
  - ordering: Order by field (e.g., -created_at, start_time)
```

#### Get Event Details
```
GET /api/events/{id}/
```

#### Update Event (Organizer only)
```
PUT /api/events/{id}/
PATCH /api/events/{id}/
Headers: Authorization: Bearer <access_token>
```

#### Delete Event (Organizer only)
```
DELETE /api/events/{id}/
Headers: Authorization: Bearer <access_token>
```

### RSVP Endpoints

#### RSVP to Event
```
POST /api/events/{event_id}/rsvp/
Headers: Authorization: Bearer <access_token>
Body: {
  "status": "Going" | "Maybe" | "Not Going"
}
```

#### Update RSVP Status
```
PATCH /api/events/{event_id}/rsvp/{user_id}/
Headers: Authorization: Bearer <access_token>
Body: {
  "status": "Going" | "Maybe" | "Not Going"
}
```

### Review Endpoints

#### Create Review
```
POST /api/events/{event_id}/reviews/
Headers: Authorization: Bearer <access_token>
Body: {
  "rating": 1-5,
  "comment": "Review comment"
}
```

#### List Reviews for Event
```
GET /api/events/{event_id}/reviews/
```

### User Profile Endpoints

#### Get/Update Profile
```
GET /api/profiles/
PUT /api/profiles/{id}/
PATCH /api/profiles/{id}/
Headers: Authorization: Bearer <access_token>
```

## Example Usage

### 1. Create a User and Get Token

```bash
# Create user via Django admin or shell
python manage.py createsuperuser

# Or via API (if user registration endpoint exists)
# Then get token
curl -X POST http://localhost:8000/api/token/ \
  -H "Content-Type: application/json" \
  -d '{"username": "your_username", "password": "your_password"}'
```

### 2. Create an Event

```bash
curl -X POST http://localhost:8000/api/events/ \
  -H "Authorization: Bearer <your_access_token>" \
  -H "Content-Type: application/json" \
  -d '{
    "title": "Django Workshop",
    "description": "Learn Django REST Framework",
    "location": "Online",
    "start_time": "2024-12-20T10:00:00Z",
    "end_time": "2024-12-20T12:00:00Z",
    "is_public": true
  }'
```

### 3. RSVP to Event

```bash
curl -X POST http://localhost:8000/api/events/1/rsvp/ \
  -H "Authorization: Bearer <your_access_token>" \
  -H "Content-Type: application/json" \
  -d '{"status": "Going"}'
```

### 4. Leave a Review

```bash
curl -X POST http://localhost:8000/api/events/1/reviews/ \
  -H "Authorization: Bearer <your_access_token>" \
  -H "Content-Type: application/json" \
  -d '{
    "rating": 5,
    "comment": "Great event!"
  }'
```

## Testing

Run the test suite:

```bash
python manage.py test
```

Or run specific test classes:

```bash
python manage.py test events.tests.EventAPITestCase
python manage.py test events.tests.RSVPAPITestCase
python manage.py test events.tests.ReviewAPITestCase
```

