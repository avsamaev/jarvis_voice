package local.jarvis.samsung;

import android.app.*;
import android.content.*;
import android.widget.*;
import java.io.File;
import java.nio.file.Files;
import android.util.Base64;
import org.json.*;

final class City {
 private final Activity host;
 private final Button button;
 private final SharedPreferences prefs;
 private String selected="";
 City(Activity a,Button b){
  host=a;button=b;prefs=a.getSharedPreferences("prefs",0);
  b.setOnClickListener(v->prompt());
  query("get",true);
 }
 private void prompt(){
  EditText field=new EditText(host);
  field.setSingleLine(true);field.setHint("Название города");
  AlertDialog.Builder box=new AlertDialog.Builder(host)
   .setTitle("Для какого города нужен прогноз?")
   .setMessage((selected.isEmpty()?"":"Сейчас выбран "+selected+".\n\n")+
    "Укажите населённый пункт без региона. Open-Meteo получит название для поиска и координаты города для прогноза. GPS не нужен.")
   .setView(field)
   .setPositiveButton("Найти",(d,w)->{
     String name=field.getText().toString().trim();
     if(name.length()<2||name.length()>90){Toast.makeText(host,"Введите от 2 до 90 букв",1).show();prompt();}
     else query("find "+name,false);
   })
   .setNegativeButton("Позже",(d,w)->prefs.edit().putBoolean("geoLater",true).apply());
  if(!selected.isEmpty())box.setNeutralButton("Сбросить",(d,w)->query("clear",false));
  box.show();
 }
 private void query(String command,boolean initial){
  button.setEnabled(false);
  new Thread(()->{
   try{
    byte[] key=Base64.decode(Files.readAllBytes(new File(host.getFilesDir(),"pair").toPath()),0);
    byte[][] reply=new byte[1][];
    int status=Listen.exchange(("G"+command).getBytes("UTF-8"),key,reply);
    if(status!=200)throw new java.io.IOException();
    JSONObject result=new JSONObject(new String(reply[0],"UTF-8"));
    host.runOnUiThread(()->{
     if(host.isDestroyed()||host.isFinishing())return;
     button.setEnabled(true);
     JSONArray choices=result.optJSONArray("choices");
     if(choices!=null){
      if(choices.length()==0){Toast.makeText(host,"Город не найден. Уточните название",1).show();prompt();return;}
      String[] items=new String[choices.length()];
      for(int i=0;i<items.length;i++)items[i]=choices.optJSONObject(i).optString("label");
      new AlertDialog.Builder(host).setTitle("Выберите населённый пункт")
       .setItems(items,(d,i)->query("set "+choices.optJSONObject(i).optString("id"),false))
       .setNegativeButton("Другой город",(d,w)->prompt()).show();
      return;
     }
     JSONObject city=result.optJSONObject("current");
     selected=city==null?"":city.optString("label");
     button.setText(city==null?"Город для погоды":"Город для погоды • "+city.optString("name"));
     if(initial&&city==null&&!prefs.getBoolean("geoLater",false))prompt();
     if(!initial)Toast.makeText(host,city==null?"Город сброшен":selected,1).show();
    });
   }catch(Exception e){
    host.runOnUiThread(()->{
     if(host.isDestroyed())return;
     button.setEnabled(true);
     if(!initial)Toast.makeText(host,"Не удалось обновить город. Проверьте подключение к серверу",1).show();
     else if(!prefs.getBoolean("geoLater",false)&&!host.isFinishing())prompt();
    });
   }
  }).start();
 }
}
