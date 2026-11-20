# projet-DM
<<<<<<< HEAD

## Octroi Décentralisé de Crédit & Analyse de Solvabilité

### Project Objective

Develop a multi-agent credit risk assessment system that evaluates borrower default risk using historical financial information.

### Datasets

- **Home Credit Default Risk:** Main dataset for borrower solvency prediction.
- **Credit Card Fraud Detection:** Separate auxiliary experiment for fraudulent transaction detection.

The datasets are shared separately through Google Drive. See the data setup instructions before running the notebooks.

### Machine Learning Models

1. **RNN — Transaction Agent:** Analyzes applicants' monthly credit-card history.
2. **Random Forest — Profile Agent:** Analyzes applicant and socio-professional characteristics.
3. **Logistic Regression — Decision Agent:** Combines model outputs to estimate default risk.

### Multi-Agent Architecture

1. Application Agent
2. Transaction Agent
3. Profile Agent
4. Decision Agent
5. Coordinator Agent

### Technologies

- Python
- Pandas and NumPy
- Scikit-learn
- TensorFlow / Keras
- Flask
- HTML, CSS and JavaScript

### Project Structure

- `data/`: Local datasets and processed data
- `notebooks/`: Data exploration and model experiments
- `src/`: Models, preprocessing and agents
- `models/`: Trained models
- `website/`: Web application
- `tests/`: Project tests
- `reports/`: Results and figures
- `docs/`: Technical documentation

### Project Status

Data preparation and exploratory analysis in progress.

### Setup

1. Clone the repository.
2. Create and activate a Python virtual environment.
3. Install dependencies using `pip install -r requirements.txt`.
4. Download the project datasets from the team's shared storage.
5. Place the CSV files in `data/raw/`.
6. Select the project Python environment in VS Code.

### Team

Collaborative university project — Data Mining.
