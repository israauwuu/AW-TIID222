from flask import Flask, redirect, render_template, request, session, url_for, flash
from flask_mysqldb import MySQL
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.config["TEMPLATES_AUTO_RELOAD"] = True

#
#  CONEXIÓN
app.config['MYSQL_HOST'] = 'localhost'
app.config['MYSQL_USER'] = 'root'
app.config['MYSQL_PASSWORD'] = ''
app.config['MYSQL_DB'] = 'dbflask'

app.secret_key = 'mysecretkey'

mysql = MySQL(app)


# INICIO
@app.route("/")
def home():
    return render_template("login.html")


# REGISTRO DE USUARIOS
@app.route("/registro", methods=["GET", "POST"])
def registro():

    if request.method == "POST":

        nombre = request.form["nombre"]
        apellido_p = request.form["apellido_p"]
        apellido_m = request.form["apellido_m"]
        correo = request.form["correo"]
        password = request.form["password"]

        con = mysql.connection.cursor()

        # Comprobar si el correo ya existe
        con.execute(
            "SELECT id FROM usuarios WHERE correo = %s",
            (correo,)
        )

        if con.fetchone():
            con.close()
            flash("El correo ya está registrado")

            if session.get("rol") == "Administrador":
                return redirect(url_for("admin"))

            return redirect(url_for("registro"))

        # Determinar el rol según quién registra
        if session.get("rol") == "Administrador":

            id_rol = request.form["id_rol"]

        else:

            con.execute(
                "SELECT id_rol FROM roles WHERE nombre = %s",
                ("Usuario",)
            )

            rol = con.fetchone()

            if not rol:
                con.close()
                flash("No se encontró el rol Usuario")
                return redirect(url_for("registro"))

            id_rol = request.form["id_rol"]

        # Generar hash de contraseña
        password_hash = generate_password_hash(password)

        # Insertar usuario
        con.execute("""
            INSERT INTO usuarios
            (nombre, apellido_p, apellido_m, correo, password, id_rol)
            VALUES (%s, %s, %s, %s, %s, %s)
        """, (
            nombre,
            apellido_p,
            apellido_m,
            correo,
            password_hash,
            id_rol
        ))

        mysql.connection.commit()
        con.close()

        flash("El usuario fue agregado correctamente")

        if session.get("rol") == "Administrador":
            return redirect(url_for("admin"))

        return redirect(url_for("login"))

    return render_template("registro.html")


# INICIO DE SESIÓN
@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        correo = request.form["correo"]
        password = request.form["password"]

        cursor = mysql.connection.cursor()

        sql = """
            SELECT
                usuarios.id,
                usuarios.nombre,
                usuarios.apellido_p,
                usuarios.apellido_m,
                usuarios.correo,
                usuarios.password,
                roles.nombre
            FROM usuarios
            INNER JOIN roles
                ON usuarios.id_rol = roles.id_rol
            WHERE usuarios.correo = %s
        """

        cursor.execute(sql, (correo,))
        usuario = cursor.fetchone()
        cursor.close()

        # Comprobar correo y contraseña
        if usuario and check_password_hash(usuario[5], password):

            session["id_usuario"] = usuario[0]
            session["nombre"] = usuario[1]
            session["rol"] = usuario[6]

            # Redirigir según el rol
            if session["rol"] == "Administrador":
                return redirect(url_for("admin"))

            return redirect(url_for("usuario"))

        return render_template(
            "login.html"
        )

    return render_template("login.html")


@app.route('/eliminar_usuario', methods=['POST'])
def eliminar_usuario():

    id = request.form['id']

    cursor = mysql.connection.cursor()

    cursor.execute("DELETE FROM usuarios WHERE id = %s", (id,))

    mysql.connection.commit()

    cursor.close()

    flash('Usuario eliminado correctamente')

    return redirect(url_for('admin'))


# PANEL DE ADMINISTRADOR
@app.route("/admin")
def admin():

    if "id_usuario" not in session:
        return redirect(url_for("login"))

    if session.get("rol") != "Administrador":
        return "Acceso denegado", 403

    # CONSULTAR TODOS LOS USUARIOS
    con = mysql.connection.cursor()

    con.execute("""
        SELECT usuarios.id,
               usuarios.nombre,
               usuarios.apellido_p,
               usuarios.apellido_m,
               usuarios.correo,
               roles.nombre
        FROM usuarios
        INNER JOIN roles
        ON usuarios.id_rol = roles.id_rol
    """)

    conUsuarios = con.fetchall()
    con.close()

    return render_template(
        "administrador.html",
        nombre=session["nombre"],
        listUsers=conUsuarios
    )


# PANEL DE USUARIO

@app.route("/usuario")
def usuario():

    if "id_usuario" not in session:
        return redirect(url_for("login"))

    if session.get("rol") != "Usuario":
        return "Acceso denegado", 403

    # CONSULTAR PRODUCTOS
    con = mysql.connection.cursor()

    con.execute("SELECT * FROM tb_producto")
    productos = con.fetchall()

    con.close()

    return render_template(
        "usuarios.html",
        nombre=session["nombre"],
        productos=productos
    )

# GUARDAR PRODUCTO
@app.route("/guardar_producto", methods=["POST"])
def guardar_producto():

    if "id_usuario" not in session:
        return redirect(url_for("login"))

    if session.get("rol") != "Usuario":
        return "Acceso denegado", 403

    nombre = request.form["Nombre"]
    descripcion = request.form["Descripcion"]
    precio = request.form["Precio"]
    stock = request.form["Stock"]

    con = mysql.connection.cursor()

    con.execute("""
        INSERT INTO tb_producto
        (nombre, descripcion, precio, stock)
        VALUES (%s, %s, %s, %s)
    """, (nombre, descripcion, precio, stock))

    mysql.connection.commit()
    con.close()

    flash("Producto guardado correctamente")

    return redirect(url_for("usuario"))


# EDITAR PRODUCTO
@app.route("/editar_producto/<int:id>")
def editar_producto(id):

    if "id_usuario" not in session:
        return redirect(url_for("login"))

    if session.get("rol") != "Usuario":
        return "Acceso denegado", 403

    con = mysql.connection.cursor()

    con.execute(
        "SELECT * FROM tb_producto WHERE id = %s",
        (id,)
    )

    producto = con.fetchone()
    con.close()

    if producto is None:
        flash("Producto no encontrado")
        return redirect(url_for("usuario"))

    return render_template(
        "editarProducto.html",
        producto=producto,
        nombre=session["nombre"]
    )


# ACTUALIZAR PRODUCTO
@app.route("/actualizar_producto/<int:id>", methods=["POST"])
def actualizar_producto(id):

    if "id_usuario" not in session:
        return redirect(url_for("login"))

    if session.get("rol") != "Usuario":
        return "Acceso denegado", 403

    nombre = request.form["Nombre"]
    descripcion = request.form["Descripcion"]
    precio = request.form["Precio"]
    stock = request.form["Stock"]

    con = mysql.connection.cursor()

    con.execute("""
        UPDATE tb_producto
        SET nombre = %s,
            descripcion = %s,
            precio = %s,
            stock = %s
        WHERE id = %s
    """, (nombre, descripcion, precio, stock, id))

    mysql.connection.commit()
    con.close()

    flash("Producto actualizado correctamente")

    return redirect(url_for("usuario"))


# ELIMINAR PRODUCTO
@app.route("/eliminar_producto/<int:id>", methods=["POST"])
def eliminar_producto(id):

    if "id_usuario" not in session:
        return redirect(url_for("login"))

    if session.get("rol") != "Usuario":
        return "Acceso denegado", 403

    con = mysql.connection.cursor()

    con.execute(
        "DELETE FROM tb_producto WHERE id = %s",
        (id,)
    )

    mysql.connection.commit()
    con.close()

    flash("Producto eliminado correctamente")

    return redirect(url_for("usuario"))


# CERRAR SESIÓN
@app.route("/logout")
def logout():

    session.clear()

    return redirect(url_for("login"))

@app.route('/editar_contrasena', methods=['POST'])
def editar_contrasena():

    id = request.form['id']
    password = request.form['password']

    # Generar hash de la nueva contraseña
    password_hash = generate_password_hash(password)

    cursor = mysql.connection.cursor()

    cursor.execute("""
        UPDATE usuarios
        SET password = %s
        WHERE id = %s
    """, (password_hash, id))

    mysql.connection.commit()
    cursor.close()

    flash('Contraseña actualizada correctamente')

    return redirect(url_for('admin'))


if __name__ == "__main__":
    app.run(port=5000, debug=True)

