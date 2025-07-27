from flask import Flask, jsonify
import mysql.connector, os

app = Flask(__name__)

def get_db_schema():
    connection = mysql.connector.connect(
        host='mysql_semchuk',
        user=os.getenv('SEMCHUK_MYSQL_USER'),
        password=os.getenv('SEMCHUK_MYSQL_PASSWORD'),
        database=os.getenv('SEMCHUK_MYSQL_DATABASE')
    )
    cursor = connection.cursor(dictionary=True)
    cursor.execute("SHOW TABLES")
    tables = cursor.fetchall()

    schema = {}
    for table_dict in tables:
        table = list(table_dict.values())[0]
        cursor.execute(f"SHOW COLUMNS FROM {table}")
        columns = cursor.fetchall()
        schema[table] = columns

    cursor.close()
    connection.close()
    return schema

@app.route("/schema", methods=["GET"])
def schema():
    schema_data = get_db_schema()
    return jsonify(schema_data)

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5001)
