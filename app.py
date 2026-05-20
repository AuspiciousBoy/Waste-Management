# Local wrapper to maintain backward compatibility for execution
from api.index import app

if __name__ == "__main__":
    app.run(debug=True)