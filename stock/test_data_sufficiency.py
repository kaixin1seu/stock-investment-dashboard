from src.model.stock_model import StockModel

# Initialize the model
model = StockModel()

# Load test data
df = model.load_processed_data('600000')
print('Data loaded, shape:', df.shape if df is not None else 'None')

# Check data sufficiency if data was loaded
if df is not None:
    result = model.check_data_sufficiency(df, 'linear_regression')
    print('Data sufficient for linear regression:', result)
    
    # Test with another model type
    result_lstm = model.check_data_sufficiency(df, 'lstm')
    print('Data sufficient for LSTM:', result_lstm)