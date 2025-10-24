# Import Packages
import pandas as pd                                                                                          # For data manipulation
import pickle                                                                                                # For saving and loading models
from sklearn.feature_extraction.text import TfidfVectorizer                                                  # For text vectorization
from sklearn.model_selection import train_test_split                                                         # For splitting data
import tensorflow as tf                                                                                      # For building and training the model
from tensorflow.keras.models import Sequential                                                               # For creating a sequential model   
from tensorflow.keras.layers import Dense, Dropout                                                           # For the model layers
from tensorflow.keras.losses import BinaryCrossentropy                                                       # For the bianry classification loss function
from tensorflow.keras.optimizers import Adam                                                                 # For the binary classification optimizer
from scipy.sparse import hstack as sparse_hstack                                                             # For combining sparse matrices
from tensorflow.keras.callbacks import EarlyStopping                                                         # For early stopping during training
from tensorflow.keras.regularizers import l2                                                                 # For regularization
from sklearn.metrics import classification_report                                                            # For model evaluation

# Load and create dataframe
order = ['sender', 'subject', 'body', 'urls', 'label']                                                       # Column order for datasets
df1 = pd.read_csv('dataset/CEAS_08.csv')                                                                     # First dataset
df2 = pd.read_csv('dataset/SpamAssasin.csv')                                                                 # Second dataset
df3 = pd.read_csv('dataset/Nazario.csv')                                                                     # Third dataset
df4 = pd.read_csv('dataset/Nigerian_Fraud.csv')                                                              # Fourth dataset
df5 = pd.read_csv('dataset/research_scam.csv')                                                               # Fifth dataset which consists of our own scam emails
df1 = df1[order]                                                                                             # Reorder columns for first dataframe
df2 = df2[order]                                                                                             # Reorder columns for second dataframe
df3 = df3[order]                                                                                             # Reorder columns for third dataframe
df4 = df4[order]                                                                                             # Reorder columns for fourth dataframe
df5 = df5[order]                                                                                             # Reorder columns for fifth dataframe
combined_df = pd.concat([df1, df2, df3, df4, df5], ignore_index=True)                                        # Combine all the dataframe into one dataframe


text_data = (                                                                                                # Combine the sender, subject, and body text columns into a single text feature, each separated by a space
    combined_df['sender'].fillna('') + ' ' +
    combined_df['subject'].fillna('') + ' ' +
    combined_df['body'].fillna('') + ' '
)
tfidf = TfidfVectorizer(                                                                                     # Initialize the tf-idf vectorizer that will convert the text data into numerical features
    max_features=200,                                                                                        # Chooses the top 200 features based on which ones have the highest frequency across the dataset
    ngram_range=(1, 2),                                                                                      # Considers single words or 2 consecutive words as features
    stop_words='english',                                                                                    # Ignores common English words that may not add significant meaning        
    max_df=0.85,                                                                                             # Ignores words that appear in more than 85% of the emails in the dataset
    min_df=0.01                                                                                              # Ignores words that appear in less than 1% of the emails in the dataset
)
X_text = tfidf.fit_transform(text_data)                                                                      # Vectorize the text data to create a sparse matrix representation of the text features
X_text_dense = X_text.toarray()                                                                              # Make the matrix dense


X_urls = combined_df["urls"].fillna(0).values.reshape(-1,1)                                                  # Extract and reshape the url feature 


X = sparse_hstack([X_text, X_urls])                                                                          # Combine the text and url features into a single feature matrix
y = combined_df['label'].values                                                                              # Create the target variable array

X = X.toarray()                                                                                              # Convert the combined feature matrix to a dense array so that it can be used with TensorFlow and the model

X_train, X_test, y_train, y_test = train_test_split(X, y, stratify=y, test_size=0.3, random_state=42)        # Split the data into training and testing for both feature and target variables

model = Sequential ([                                                                                        # Create a sequential model for binary classification
      Dense(32, activation='relu', input_shape=(X_train.shape[1],), kernel_regularizer=l2(0.001)),           # Hidden layer with 32 neurons, ReLU activation function, and L2 regularization
      Dropout(0.4),                                                                                          # Dropout layer with 40% dropout rate to help prevent overfitting
      Dense(1, activation='sigmoid')                                                                         # Output layer with 1 neuron and sigmoid activation function since we are doing binary classification
])

model.compile(                                                                                               # Compile the model
    loss=tf.keras.losses.BinaryCrossentropy(),                                                               # Since we are doing binary classification, we have to use Binary CrossEntropy as the loss function
    optimizer=tf.keras.optimizers.Adam(0.0001),                                                              # Adam optimizer that updates the model weights during training with a learning rate of 0.0001
    metrics=['accuracy']                                                                                     # As we compile the model, we track accuracy to measure the model's performance
)

early_stop = EarlyStopping(                                                                                  # Early stopping to prevent overfitting
    monitor='val_loss',                                                                                      # Tracks the validation loss during training
    patience=5,                                                                                              # If the validation loss does not improve for 5 consecutives epochs, the training stops early to show signs of overfitting
    restore_best_weights=True                                                                                # Restores the model weights from the epoch with the best validation loss at the end of training to ensure the best model is retained
)

model.fit(                                                                                                   # Train the model
    X_train, y_train,                                                                                        # Use the training data
    epochs=50,                                                                                               # Trains for 50 epochs
    validation_data=(X_test, y_test),                                                                        # Use the testing data for validation during the training process
    batch_size=32,                                                                                           # Uses 32 samples per gradient update
    callbacks=[early_stop]                                                                                   # Integrates early stopping to monitor validation loss and prevent overfitting
)

loss, accuracy = model.evaluate(X_test, y_test)                                                              # Evaluate the model on the test data
print(f"\nTest accuracy: {accuracy:.2f}")                                                                    # Shows the accuracy of the model during this round of training

y_pred = model.predict(X_test)                                                                               # Generates predictions on the test data
y_pred = (y_pred > 0.5).astype(int)                                                                          # Using a threshold of 0.5, catergorize the prediction into either 0 (not a scam) or 1 (scam)
print(classification_report(y_test, y_pred))                                                                 # Prints a detailed classification report to show recall, precision, and accuracy for the model

model.save("savedmodels/final_model.h5")                                                                     # Save the trained model in .h5 file so that we can use it in our inference script

with open("savedmodels/tfidf_vectorizer.pkl", "wb") as f:                                                    # Save the tf-idf vectorizer in a pickle file so that we can use it in our inference script
    pickle.dump(tfidf, f)
