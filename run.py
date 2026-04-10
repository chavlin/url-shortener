from src.database import engine
from src.models import Base
from src.routes import create_app

Base.metadata.create_all(engine)

app = create_app()

# For production: implement gunicorn to support multiple worker
# processes and stop using the flask development server:
app.run(host="0.0.0.0", debug=True)
