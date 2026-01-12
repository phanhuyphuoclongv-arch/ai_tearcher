"""Extract concept map table structures from database"""
import pymysql

connection = pymysql.connect(
    host='localhost',
    user='root',
    password='123456',
    database='ai_teacher',
    charset='utf8mb4'
)

try:
    with connection.cursor() as cursor:
        # Get concept_node structure
        cursor.execute("SHOW CREATE TABLE concept_node")
        result = cursor.fetchone()
        print("-- concept_node table:")
        print(result[1])
        print("\n")

        # Get concept_edge structure
        cursor.execute("SHOW CREATE TABLE concept_edge")
        result = cursor.fetchone()
        print("-- concept_edge table:")
        print(result[1])

finally:
    connection.close()
