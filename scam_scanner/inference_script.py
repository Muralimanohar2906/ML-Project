# Import Packages
import pickle                                                                                              # For loading td-idf vectorizer we saved in the model script
import numpy as np                                                                                         # For create 2D array             
import tensorflow as tf                                                                                    # For using the model we created
from tensorflow.keras.models import load_model                                                             # For loading the trained model we saved in the model script
from scipy.sparse import hstack                                                                            # For combining sparse matrices

model = load_model("savedmodels/final_model.h5")                                                           # Load the trained model we made in the model script

with open("savedmodels/tfidf_vectorizer.pkl", "rb") as f:                                                  # Load the tf-idf vectorizer we made in the model script
    tfidf = pickle.load(f)

def preprocess_input(text, url):                                                                           # Preprocess the input text and number of urls to match the format the model was trained on
    X_text = tfidf.transform([text])                                                                       # Using the tf-idf, convert the input text string into a sparse numerical matrix for the model to understand   
    X_url = np.array([[url]])                                                                              # Make a 2D array for the number of urls in the input since the model was trained on a 2D array
    X = hstack([X_text, X_url])                                                                            # Combine the text and url features into a single feature matrix
    X = X.toarray()                                                                                        # Convert the combined feature matrix to an array so it is compatible with TensorFlow and the model
    return X                                                                                               # Return the preprocessed input we created

def predict_label(text, url):
    X_input = preprocess_input(text, url)                                                                  # Given the input text and number of urls, use the previous function to preprocess the input
    prediction = model.predict(X_input)                                                                    # Use the model we created to make a prediction on the preprocessed input
    label = int(prediction[0][0] > 0.5)                                                                    # Using the threshold of 0.5, catergorize the prediction into either 0 (not a scam) or 1 (scam)
    return label                                                                                           # Return the predicted label

if __name__ == "__main__":                                                                                 # When this script is run directly, the following code will execute and we can test our model on our own example input
    text = "leofredrick0111@gmail.com Approved Remote Job Applicant Chosen applicant, A job offer has been approved for you through the school's recruiting unit. You will receive payment in a timely manner for individualized secretarial and administrative tasks. To apply and know more about this offer, check your eligibility by visiting the  Application Portal Good Luck"
    url = 1
    print("Prediction:", predict_label(text, url))