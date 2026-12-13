# VEYRO Backend

VEYRO is a logistics and shipment tracking platform. This repository is the Django backend: authentication, shipment creation, pricing and quotes, tracking events, notifications, support tickets and the admin panel API.

**Frontend repository:** https://github.com/jibareekumma/veyro-logistics-software-.git

**Live frontend:** https://veyro-logistics.netlify.app

---

## Tech Stack

| Layer | Technology |
| --- | --- |
| Framework | Django, Django REST Framework |
| Database | PostgreSQL | SupaBase |
| Hosting | Render |

---

## What the Backend Handles

* Customer registration, login and Google sign-in
* Shipment creation with generated tracking IDs
* Price and delivery estimates, and quotes, using the same pricing logic
* Shipment tracking events and the live status timeline
* Edit and delete of a shipment while it is still pending
* Saved addresses
* Notifications and email alerts when a problem is reported on a parcel
* Support tickets and admin replies
* Admin panel: hubs, routes, pricing, parcel management, exceptions, customers, staff and roles

---

## Django Apps

| App | Purpose |
| --- | --- |
| `accounts` | Users, authentication, profiles |
| `addresses` | Saved addresses |
| `config` | Project settings and URL configuration |
| `notification` | In-app notifications and email alerts |
| `shipments` | Shipments, shipment events, pricing and quotes |
| `adminpanel` | Admin APIs, staff and customer management, permissions |

Pricing logic lives in `shipments/pricing.py` and `shipments/quotes.py`.

---

## Roles and Permissions

| Role | Access |
| --- | --- |
| Customer | Own shipments, quotes, tracking, addresses, support tickets |
| Staff | Admin APIs for shipments, parcels and support (`IsStaffMember`) |
| Super Admin | Staff invitations, staff and role management (`IsSuperAdmin`) |

---

## Shipment Statuses

`Pending` → `Processing` → `In Transit` → `Out for Delivery` → `Delivered`

Exception states: `Delayed`, `Failed Delivery`, `Returned`

Every status change is stored as a shipment event, which feeds the customer's tracking timeline. When staff report a problem on a parcel, the customer is notified on the tracking page and by email.

---

## Supported Countries

Canada, UK, USA, Nigeria, Ghana, Kenya, South Africa, Germany, France and UAE. Initial launch scope is the USA and Canada.

---

## Getting Started

### Prerequisites

* Python 3.10 or later
* A PostgreSQL database (local or Supabase)

### Installation

```bash
git clone <your-backend-repo-url>
cd <your-backend-folder>
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

On Windows, activate the virtual environment with `venv\Scripts\activate`.

### Environment Variables

Create a `.env` file in the project root:

```env
SECRET_KEY=your-django-secret-key
DEBUG=True
DATABASE_URL=postgresql://user:password@host:port/dbname
ALLOWED_HOSTS=localhost,127.0.0.1
CORS_ALLOWED_ORIGINS=http://localhost:5173
```

### Database and Server

```bash
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

The API runs at `http://localhost:8000`.

---

## Deployment

* **Hosting:** Render web service.
* **Database:** Supabase Postgres, connected through the session pooler and set as `DATABASE_URL` on the Render web service.
* Set `SECRET_KEY`, `DEBUG=False`, `ALLOWED_HOSTS` and `CORS_ALLOWED_ORIGINS` (your Netlify URL) in the Render environment settings.

---

## Roadmap

* Forgot/reset password
* Online payments
* Reports and analytics endpoints
* Multi-tenant mode where logistics companies register and customers find a company by name to track shipments

---

## Author

**Solomon Ekumma ThankGod (devJibare)**
Full stack developer, JIBARE DEVELOPMENT AND SEO

GitHub: https://github.com/jibareekumma