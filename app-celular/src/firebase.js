/* Firebase para la app. En la web se usan los archivos compat de jsdelivr; acá van adentro y sin la ventana de Google,
   que en iPhone deja el inicio de sesión colgado (carga un iframe que no admite capacitor://). */
import firebase from 'firebase/compat/app';
import 'firebase/compat/auth';
import 'firebase/compat/firestore';
import { initializeAuth, indexedDBLocalPersistence, browserLocalPersistence } from 'firebase/auth';

window.firebase = firebase;
window.iniciarFirebase = config => {
  initializeAuth(firebase.initializeApp(config), { persistence:[indexedDBLocalPersistence, browserLocalPersistence] });
};
