package cz.stromar

import android.content.BroadcastReceiver
import android.content.Context
import android.content.Intent

/* Hned po instalaci nové verze smaže stažený soubor, i když appku ještě nikdo neotevřel. */
class UpdatedReceiver : BroadcastReceiver() {
    override fun onReceive(c: Context, i: Intent) {
        if (i.action == Intent.ACTION_MY_PACKAGE_REPLACED) UpdateFile.cleanup(c.applicationContext)
    }
}
